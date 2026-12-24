/**
 * Bug-hunt harness for the repayment ALLOCATION layer. Drives real repayments through the classic
 * transaction processors (FineractStyle, RBI, Creocore, HeavensFamily) via the public
 * handleRepaymentSchedule entry point, reads the resulting allocation off the real installment domain
 * objects, and checks invariants derived from the processors' OWN DOCUMENTED INTENT (an oracle
 * independent of the allocation code):
 *   C  conservation      : sum of allocated components + overpayment == transaction amount
 *   O  no over-allocation: each installment component paid <= its original due
 *   R  RBI interest-first: (RBI only, per its javadoc) no principal paid while any DUE interest remains
 * Reports every violation with numbers. stubOnly mocks avoid the Mockito memory artefact.
 */
package org.apache.fineract.portfolio.loanaccount.domain.transactionprocessor.impl;

import java.math.BigDecimal;
import java.math.MathContext;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.apache.fineract.infrastructure.businessdate.domain.BusinessDateType;
import org.apache.fineract.infrastructure.core.domain.ActionContext;
import org.apache.fineract.infrastructure.core.domain.ExternalId;
import org.apache.fineract.infrastructure.core.domain.FineractPlatformTenant;
import org.apache.fineract.infrastructure.core.service.ExternalIdFactory;
import org.apache.fineract.infrastructure.core.service.ThreadLocalContextUtil;
import org.apache.fineract.organisation.monetary.domain.MonetaryCurrency;
import org.apache.fineract.organisation.monetary.domain.Money;
import org.apache.fineract.organisation.monetary.domain.MoneyHelper;
import org.apache.fineract.organisation.office.domain.Office;
import org.apache.fineract.portfolio.loanaccount.domain.Loan;
import org.apache.fineract.portfolio.loanaccount.domain.LoanCharge;
import org.apache.fineract.portfolio.loanaccount.domain.LoanRepaymentScheduleInstallment;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransaction;
import org.apache.fineract.portfolio.loanaccount.domain.transactionprocessor.AbstractLoanRepaymentScheduleTransactionProcessor;
import org.apache.fineract.portfolio.loanaccount.serialization.LoanChargeValidator;
import org.apache.fineract.portfolio.loanaccount.service.LoanBalanceService;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.MockedStatic;
import org.mockito.Mockito;

public class AlliumAllocationProbeTest {

    private static final MonetaryCurrency CCY = new MonetaryCurrency("USD", 2, 1);
    private static MockedStatic<MoneyHelper> MH;
    private final LocalDate origin = LocalDate.of(2023, 1, 1);
    private Office office;
    private Loan loan;
    private int violations = 0;

    @BeforeAll
    public static void init() {
        MH = Mockito.mockStatic(MoneyHelper.class);
        MH.when(MoneyHelper::getMathContext).thenReturn(new MathContext(12, RoundingMode.HALF_EVEN));
        MH.when(MoneyHelper::getRoundingMode).thenReturn(RoundingMode.HALF_EVEN);
    }

    @AfterAll
    public static void destruct() { MH.close(); }

    @BeforeEach
    public void setUp() {
        office = Mockito.mock(Office.class, Mockito.withSettings().stubOnly());
        loan = Mockito.mock(Loan.class, Mockito.withSettings().stubOnly());
        ThreadLocalContextUtil.setTenant(new FineractPlatformTenant(1L, "default", "Default", "Asia/Kolkata", null));
        ThreadLocalContextUtil.setActionContext(ActionContext.DEFAULT);
    }

    @AfterEach
    public void tearDown() { ThreadLocalContextUtil.reset(); }

    private AbstractLoanRepaymentScheduleTransactionProcessor make(String name) {
        ExternalIdFactory eif = Mockito.mock(ExternalIdFactory.class, Mockito.withSettings().stubOnly());
        LoanChargeValidator lcv = Mockito.mock(LoanChargeValidator.class, Mockito.withSettings().stubOnly());
        LoanBalanceService lbs = Mockito.mock(LoanBalanceService.class, Mockito.withSettings().stubOnly());
        return switch (name) {
            case "FineractStyle" -> new FineractStyleLoanRepaymentScheduleTransactionProcessor(eif, lcv, lbs);
            case "RBI" -> new RBILoanRepaymentScheduleTransactionProcessor(eif, lcv, lbs);
            case "Creocore" -> new CreocoreLoanRepaymentScheduleTransactionProcessor(eif, lcv, lbs);
            case "HeavensFamily" -> new HeavensFamilyLoanRepaymentScheduleTransactionProcessor(eif, lcv, lbs);
            default -> throw new IllegalArgumentException(name);
        };
    }

    private LoanRepaymentScheduleInstallment inst(int n, LocalDate from, LocalDate due,
            double principal, double interest, double fee, double penalty) {
        return new LoanRepaymentScheduleInstallment(loan, n, from, due, BigDecimal.valueOf(principal),
                BigDecimal.valueOf(interest), BigDecimal.valueOf(fee), BigDecimal.valueOf(penalty), false, null, BigDecimal.ZERO);
    }

    private static double d(Money m) { return m == null ? 0.0 : m.getAmount().doubleValue(); }

    private void bad(String proc, String scen, String inv, String detail) {
        violations++;
        System.out.printf("VIOLATION %-13s %-22s [%s] %s%n", proc, scen, inv, detail);
    }

    /** Run one scenario and check the invariants. dueDates<=txnDate are "due". */
    private void runScenario(String proc, String scen, List<LoanRepaymentScheduleInstallment> sched,
            double amount, LocalDate txnDate, boolean rbiInterestFirst) {
        ThreadLocalContextUtil.setBusinessDates(new HashMap<>(Map.of(BusinessDateType.BUSINESS_DATE, txnDate)));
        AbstractLoanRepaymentScheduleTransactionProcessor p = make(proc);
        LoanTransaction txn = LoanTransaction.repayment(office, Money.of(CCY, BigDecimal.valueOf(amount)), null, txnDate, ExternalId.empty());
        Money unprocessed;
        try {
            List<LoanTransaction> txns = new ArrayList<>();
            txns.add(txn);
            unprocessed = p.handleRepaymentSchedule(txns, CCY, sched, new HashSet<LoanCharge>());
        } catch (Throwable e) {
            bad(proc, scen, "EXCEPTION", e.getClass().getSimpleName() + ": " + e.getMessage());
            return;
        }
        // read allocation
        double allocated = 0, dueInterestOutstanding = 0, principalPaid = 0;
        for (LoanRepaymentScheduleInstallment i : sched) {
            double pp = d(i.getPrincipalCompleted(CCY)), ip = d(i.getInterestPaid(CCY)),
                   fp = d(i.getFeeChargesPaid(CCY)), pen = d(i.getPenaltyChargesPaid(CCY));
            allocated += pp + ip + fp + pen;
            principalPaid += pp;
            // O: no component paid beyond its original due
            if (pp > d(i.getPrincipal(CCY)) + 0.005) bad(proc, scen, "over-principal", String.format("inst %d paid %.2f > due %.2f", i.getInstallmentNumber(), pp, d(i.getPrincipal(CCY))));
            if (ip > d(i.getInterestCharged(CCY)) + 0.005) bad(proc, scen, "over-interest", String.format("inst %d paid %.2f > due %.2f", i.getInstallmentNumber(), ip, d(i.getInterestCharged(CCY))));
            // D: DOCUMENTED ORDER — every classic processor's javadoc states interest is paid before
            // principal ("pays off components in order of interest, then principal"). So on any
            // installment, principal must not be paid while that installment's own interest remains.
            if (pp > 0.005 && d(i.getInterestOutstanding(CCY)) > 0.005)
                bad(proc, scen, "doc-order interest-first", String.format("inst %d: principal paid %.2f while its interest %.2f unpaid (javadoc says interest first)", i.getInstallmentNumber(), pp, d(i.getInterestOutstanding(CCY))));
            if (!i.getDueDate().isAfter(txnDate)) dueInterestOutstanding += d(i.getInterestOutstanding(CCY));
        }
        // C: conservation — allocated + overpayment == transaction amount
        double conserved = allocated + d(unprocessed);
        if (Math.abs(conserved - amount) > 0.005)
            bad(proc, scen, "conservation", String.format("allocated %.2f + overpay %.2f = %.2f != amount %.2f", allocated, d(unprocessed), conserved, amount));
        // R: RBI global interest-first — no principal paid while due interest remains
        if (rbiInterestFirst && principalPaid > 0.005 && dueInterestOutstanding > 0.005)
            bad(proc, scen, "interest-first", String.format("principal paid %.2f while due interest %.2f still outstanding", principalPaid, dueInterestOutstanding));
        // debug: prove real allocation happened (not a vacuous conservation pass)
        System.out.printf("ALLOC %-13s %-22s amt=%.2f -> principalPaid=%.2f allocated=%.2f overpay=%.2f dueIntOut=%.2f%n",
                proc, scen, amount, principalPaid, allocated, d(unprocessed), dueInterestOutstanding);
    }

    @Test
    public void probe() {
        String[] procs = { "FineractStyle", "RBI", "Creocore", "HeavensFamily" };
        for (String proc : procs) {
            boolean rbi = proc.equals("RBI");
            // a fresh schedule per scenario (installments are mutated by processing)
            // S1: on-time exact payment of one installment (P100 I10 F0 Pen0), amount 110
            runScenario(proc, "ontime-exact", List.of(inst(1, origin, origin.plusMonths(1), 100, 10, 0, 0)), 110, origin.plusMonths(1), rbi);
            // S2: on-time partial (amount 50 of 110)
            runScenario(proc, "ontime-partial", List.of(inst(1, origin, origin.plusMonths(1), 100, 10, 0, 0)), 50, origin.plusMonths(1), rbi);
            // S3: overpayment (amount 200 of 110)
            runScenario(proc, "overpayment", List.of(inst(1, origin, origin.plusMonths(1), 100, 10, 0, 0)), 200, origin.plusMonths(1), rbi);
            // S4: two installments, pay both exactly (2 x (P100 I10)) amount 220 on the 2nd due date
            runScenario(proc, "two-exact", twoInst(), 220, origin.plusMonths(2), rbi);
            // S5: two overdue installments, PARTIAL payment 40 (< total interest 20? no, =2x10=20; use 25) — RBI: all interest (20) before any principal
            runScenario(proc, "rbi-partial-two-overdue", twoInst(), 25, origin.plusMonths(3), rbi);
            // S6: two installments with fees+penalties, partial 15 — allocation order stress
            runScenario(proc, "charges-partial", List.of(inst(1, origin, origin.plusMonths(1), 100, 10, 5, 5)), 15, origin.plusMonths(2), rbi);
            // S7: advance payment (txn before installment start): amount 60 on installment due next month, paid this month
            runScenario(proc, "advance", List.of(inst(1, origin.plusMonths(1), origin.plusMonths(2), 100, 10, 0, 0)), 60, origin, rbi);
        }
        System.out.println("ALLOCATION_VIOLATIONS=" + violations);
    }

    private List<LoanRepaymentScheduleInstallment> twoInst() {
        List<LoanRepaymentScheduleInstallment> s = new ArrayList<>();
        s.add(inst(1, origin, origin.plusMonths(1), 100, 10, 0, 0));
        s.add(inst(2, origin.plusMonths(1), origin.plusMonths(2), 100, 10, 0, 0));
        return s;
    }
}

/**
 * Root-cause probe for the OutOfMemoryError seen on a $3.33 / 120-month loan. Two questions:
 * (1) is it a Mockito artefact (invocation recording accumulating), isolated by using stubOnly mocks
 *     that do not record invocations; and
 * (2) is it "long term" or "tiny principal" or their interaction, isolated by a small matrix.
 * Prints wall-clock and schedule size per case; catches Throwable so one OOM does not abort the rest.
 */
package org.apache.fineract.portfolio.loanproduct.calc;

import java.math.BigDecimal;
import java.math.MathContext;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import org.apache.fineract.infrastructure.core.service.ThreadLocalContextUtil;
import org.apache.fineract.organisation.monetary.data.CurrencyData;
import org.apache.fineract.organisation.monetary.domain.Money;
import org.apache.fineract.organisation.monetary.domain.MoneyHelper;
import org.apache.fineract.portfolio.common.domain.DaysInMonthType;
import org.apache.fineract.portfolio.common.domain.DaysInYearType;
import org.apache.fineract.portfolio.common.domain.PeriodFrequencyType;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.DefaultScheduledDateGenerator;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.LoanScheduleModelRepaymentPeriod;
import org.apache.fineract.portfolio.loanproduct.calc.data.ProgressiveLoanInterestScheduleModel;
import org.apache.fineract.portfolio.loanproduct.domain.ILoanConfigurationDetails;
import org.apache.fineract.portfolio.loanproduct.domain.InterestCalculationPeriodMethod;
import org.apache.fineract.portfolio.loanproduct.domain.InterestMethod;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.mockito.MockedStatic;
import org.mockito.Mockito;

class AlliumOomProbeTest {

    private static final ProgressiveEMICalculator emiCalculator = new ProgressiveEMICalculator(new DefaultScheduledDateGenerator());
    private static MockedStatic<ThreadLocalContextUtil> tlc;
    private static MockedStatic<MoneyHelper> mh;
    private static final MathContext mc = new MathContext(12, RoundingMode.HALF_EVEN);
    private static final CurrencyData currency = new CurrencyData("USD", "USD", 2, 1, "$", "USD");

    @BeforeAll
    public static void init() {
        tlc = Mockito.mockStatic(ThreadLocalContextUtil.class);
        mh = Mockito.mockStatic(MoneyHelper.class);
        mh.when(MoneyHelper::getRoundingMode).thenReturn(RoundingMode.HALF_EVEN);
        mh.when(MoneyHelper::getMathContext).thenReturn(new MathContext(12, RoundingMode.HALF_EVEN));
    }

    @AfterAll
    public static void tearDown() {
        tlc.close();
        mh.close();
    }

    // stubOnly => Mockito does NOT record invocations, so millions of calls do not accumulate memory
    private static ILoanConfigurationDetails cfg(double rate) {
        ILoanConfigurationDetails c = Mockito.mock(ILoanConfigurationDetails.class, Mockito.withSettings().stubOnly());
        Mockito.when(c.isInterestRecognitionOnDisbursementDate()).thenReturn(false);
        Mockito.when(c.getDaysInYearCustomStrategy()).thenReturn(null);
        Mockito.when(c.getCurrencyData()).thenReturn(currency);
        Mockito.when(c.getInterestMethod()).thenReturn(InterestMethod.DECLINING_BALANCE);
        Mockito.when(c.getInterestCalculationPeriodMethod()).thenReturn(InterestCalculationPeriodMethod.DAILY);
        Mockito.when(c.isAllowPartialPeriodInterestCalculation()).thenReturn(true);
        Mockito.when(c.getGraceOnPrincipalPayment()).thenReturn(0);
        Mockito.when(c.getGraceOnInterestPayment()).thenReturn(0);
        Mockito.when(c.getRepaymentPeriodFrequencyType()).thenReturn(PeriodFrequencyType.MONTHS);
        Mockito.when(c.getRepayEvery()).thenReturn(1);
        Mockito.when(c.isAllowFullTermForTranche()).thenReturn(false);
        Mockito.when(c.getAnnualNominalInterestRate()).thenReturn(BigDecimal.valueOf(rate));
        Mockito.when(c.getDaysInYearType()).thenReturn(DaysInYearType.DAYS_360.getValue());
        Mockito.when(c.getDaysInMonthType()).thenReturn(DaysInMonthType.DAYS_30.getValue());
        return c;
    }

    private void runCase(double principal, double rate, int term) {
        long t0 = System.nanoTime();
        try {
            ILoanConfigurationDetails c = cfg(rate);
            List<LoanScheduleModelRepaymentPeriod> periods = new ArrayList<>();
            LocalDate start = LocalDate.of(2024, 1, 1);
            for (int i = 0; i < term; i++) {
                periods.add(LoanScheduleModelRepaymentPeriod.repayment(0, start.plusMonths(i), start.plusMonths(i + 1),
                        null, null, null, null, null, null, false, mc));
            }
            ProgressiveLoanInterestScheduleModel model = emiCalculator.generatePeriodInterestScheduleModel(periods, c, null, mc);
            emiCalculator.addDisbursement(model, start, Money.of(currency, BigDecimal.valueOf(principal)));
            int nInterestPeriods = model.repaymentPeriods().stream().mapToInt(rp -> rp.getInterestPeriods().size()).sum();
            double ms = (System.nanoTime() - t0) / 1e6;
            System.out.printf("OK   p=%.2f r=%.1f n=%d : %.0f ms, periods=%d, interestPeriods=%d, emi0=%s%n",
                    principal, rate, term, ms, model.repaymentPeriods().size(), nInterestPeriods,
                    model.repaymentPeriods().get(0).getEmi().getAmount().toPlainString());
        } catch (Throwable e) {
            double ms = (System.nanoTime() - t0) / 1e6;
            System.out.printf("FAIL p=%.2f r=%.1f n=%d : %.0f ms, %s: %s%n",
                    principal, rate, term, ms, e.getClass().getSimpleName(), String.valueOf(e.getMessage()));
        }
    }

    @Test
    public void probe() {
        // baseline healthy cases
        runCase(120000.0, 3.0, 12);
        runCase(120000.0, 3.0, 120);   // long term, normal principal
        // the degenerate case and neighbours: separate tiny-principal from long-term
        runCase(1000.0, 3.0, 120);
        runCase(100.0, 3.0, 120);
        runCase(10.0, 3.0, 120);
        runCase(3.33, 3.0, 60);
        runCase(3.33, 3.0, 120);       // the OOM case
        runCase(3.33, 3.0, 12);        // same tiny principal, short term
        runCase(1.0, 3.0, 120);
    }
}

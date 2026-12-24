/**
 * Licensed to the Apache Software Foundation (ASF) under one or more contributor license agreements.
 * Allium trace dumper: runs the REAL ProgressiveEMICalculator across a grid of loans and writes one
 * monitor trace per loan, so `allium monitor` can check the genuine Fineract schedule against the
 * distilled loan-schedule invariants. Not a Fineract test; a harness that reuses the calculator.
 */
package org.apache.fineract.portfolio.loanproduct.calc;

import java.io.IOException;
import java.math.BigDecimal;
import java.math.MathContext;
import java.math.RoundingMode;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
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
import org.apache.fineract.portfolio.loanproduct.calc.data.RepaymentPeriod;
import org.apache.fineract.portfolio.loanproduct.domain.ILoanConfigurationDetails;
import org.apache.fineract.portfolio.loanproduct.domain.InterestCalculationPeriodMethod;
import org.apache.fineract.portfolio.loanproduct.domain.InterestMethod;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.MockedStatic;
import org.mockito.Mockito;
import org.mockito.junit.jupiter.MockitoExtension;
import org.mockito.junit.jupiter.MockitoSettings;
import org.mockito.quality.Strictness;

@ExtendWith(MockitoExtension.class)
@MockitoSettings(strictness = Strictness.LENIENT)
class AlliumTraceDumperTest {

    private static final ProgressiveEMICalculator emiCalculator = new ProgressiveEMICalculator(new DefaultScheduledDateGenerator());
    private static MockedStatic<ThreadLocalContextUtil> threadLocalContextUtil;
    private static MockedStatic<MoneyHelper> moneyHelper;
    private static final MathContext mc = new MathContext(12, RoundingMode.HALF_EVEN);
    private static final CurrencyData currency = new CurrencyData("USD", "USD", 2, 1, "$", "USD");
    private static ILoanConfigurationDetails cfg;

    // grid of loans, incl. stress/edge cases (tiny + huge principal, 1-month + long terms, high rate)
    private static final double[] PRINCIPALS = { 1.0, 3.33, 100.0, 1000.0, 12000.0, 50000.0, 120000.0, 250000.0, 1000000.0 };
    private static final double[] RATES = { 0.1, 3.0, 6.0, 7.0, 9.9, 15.0, 25.0, 35.0 };
    private static final int[] TERMS = { 1, 2, 3, 6, 12, 24, 36, 60, 120 };
    private static final DaysInYearType[] DIY = { DaysInYearType.DAYS_360, DaysInYearType.DAYS_365, DaysInYearType.ACTUAL };

    @BeforeAll
    public static void init() {
        threadLocalContextUtil = Mockito.mockStatic(ThreadLocalContextUtil.class);
        moneyHelper = Mockito.mockStatic(MoneyHelper.class);
        moneyHelper.when(MoneyHelper::getRoundingMode).thenReturn(RoundingMode.HALF_EVEN);
        moneyHelper.when(MoneyHelper::getMathContext).thenReturn(new MathContext(12, RoundingMode.HALF_EVEN));
    }

    @AfterAll
    public static void tearDown() {
        threadLocalContextUtil.close();
        moneyHelper.close();
    }

    @BeforeEach
    public void setupDefaults() {
        cfg = Mockito.mock(ILoanConfigurationDetails.class);
        Mockito.when(cfg.isInterestRecognitionOnDisbursementDate()).thenReturn(false);
        Mockito.when(cfg.getDaysInYearCustomStrategy()).thenReturn(null);
        Mockito.when(cfg.getCurrencyData()).thenReturn(currency);
        Mockito.when(cfg.getInterestMethod()).thenReturn(InterestMethod.DECLINING_BALANCE);
        Mockito.when(cfg.getInterestCalculationPeriodMethod()).thenReturn(InterestCalculationPeriodMethod.DAILY);
        Mockito.when(cfg.isAllowPartialPeriodInterestCalculation()).thenReturn(true);
        Mockito.when(cfg.getGraceOnPrincipalPayment()).thenReturn(0);
        Mockito.when(cfg.getGraceOnInterestPayment()).thenReturn(0);
        Mockito.when(cfg.getRepaymentPeriodFrequencyType()).thenReturn(PeriodFrequencyType.MONTHS);
        Mockito.when(cfg.getRepayEvery()).thenReturn(1);
        Mockito.when(cfg.isAllowFullTermForTranche()).thenReturn(false);
    }

    private static LoanScheduleModelRepaymentPeriod periodData(LocalDate from, LocalDate due) {
        return LoanScheduleModelRepaymentPeriod.repayment(0, from, due, null, null, null, null, null, null, false, mc);
    }

    private static Money toMoney(final double v) {
        return Money.of(currency, BigDecimal.valueOf(v));
    }

    private static String s(Money m) {
        return m == null ? "0" : m.getAmount().toPlainString();
    }

    @Test
    public void dumpTraces() throws IOException {
        Path outDir = Paths.get(System.getProperty("allium.trace.dir", "/tmp/fineract_traces"));
        Files.createDirectories(outDir);
        int written = 0;
        int failed = 0;
        for (DaysInYearType diy : DIY) {
            Mockito.when(cfg.getDaysInYearType()).thenReturn(diy.getValue());
            Mockito.when(cfg.getDaysInMonthType()).thenReturn(DaysInMonthType.DAYS_30.getValue());
            for (double principal : PRINCIPALS) {
                for (double rate : RATES) {
                    for (int term : TERMS) {
                        // skip degenerate loans whose instalment would round below one currency unit
                        // (EMI ~ principal/term); these are not real products and stress the harness,
                        // not the invariants. Recorded so the skip is visible, not silent.
                        if (principal / term < 1.0) {
                            Files.writeString(outDir.resolve(String.format("SKIP_p%s_n%d.txt",
                                    BigDecimal.valueOf(principal).toPlainString().replace('.', '-'), term)),
                                    "degenerate: EMI would round below one unit");
                            continue;
                        }
                        Mockito.when(cfg.getAnnualNominalInterestRate()).thenReturn(BigDecimal.valueOf(rate));
                        String tag = String.format("p%s_r%s_n%d_%s",
                                BigDecimal.valueOf(principal).toPlainString().replace('.', '-'),
                                BigDecimal.valueOf(rate).toPlainString().replace('.', '-'), term, diy.name());
                        try {
                            List<LoanScheduleModelRepaymentPeriod> periods = new ArrayList<>();
                            LocalDate start = LocalDate.of(2024, 1, 1);
                            for (int i = 0; i < term; i++) {
                                periods.add(periodData(start.plusMonths(i), start.plusMonths(i + 1)));
                            }
                            ProgressiveLoanInterestScheduleModel model =
                                    emiCalculator.generatePeriodInterestScheduleModel(periods, cfg, null, mc);
                            emiCalculator.addDisbursement(model, start, toMoney(principal));
                            List<RepaymentPeriod> rps = model.repaymentPeriods();
                            StringBuilder sb = new StringBuilder();
                            sb.append("given disbursed=").append(BigDecimal.valueOf(principal).toPlainString()).append("\n");
                            Money opening = toMoney(principal);
                            for (int i = 0; i < rps.size(); i++) {
                                RepaymentPeriod rp = rps.get(i);
                                sb.append("period=").append(i)
                                  .append(" emi=").append(s(rp.getEmi()))
                                  .append(" interest=").append(s(rp.getDueInterest()))
                                  .append(" principal=").append(s(rp.getDuePrincipal()))
                                  .append(" outstanding_start=").append(s(opening))
                                  .append(" outstanding_end=").append(s(rp.getOutstandingLoanBalance()))
                                  .append(" is_last=").append(i == rps.size() - 1 ? "T" : "F")
                                  .append("\n");
                                opening = rp.getOutstandingLoanBalance();
                            }
                            Files.writeString(outDir.resolve("loan_" + tag + ".txt"), sb.toString());
                            written++;
                        } catch (Throwable e) {
                            // an exception/error on a well-formed loan is itself a finding; record + continue
                            StringBuilder st = new StringBuilder("THROWN: " + e.getClass().getName() + ": " + e.getMessage() + "\n");
                            StackTraceElement[] tr = e.getStackTrace();
                            for (int k = 0; k < Math.min(8, tr.length); k++) {
                                st.append("  at ").append(tr[k]).append("\n");
                            }
                            Files.writeString(outDir.resolve("FAIL_" + tag + ".txt"), st.toString());
                            failed++;
                        }
                    }
                }
            }
        }
        System.out.println("ALLIUM_TRACES_WRITTEN=" + written + " FAILED=" + failed + " dir=" + outDir);
    }
}

/**
 * Licensed to the Apache Software Foundation (ASF) under one
 * or more contributor license agreements. See the NOTICE file
 * distributed with this work for additional information
 * regarding copyright ownership. The ASF licenses this file
 * to you under the Apache License, Version 2.0 (the
 * "License"); you may not use this file except in compliance
 * with the License. You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing,
 * software distributed under the License is distributed on an
 * "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
 * KIND, either express or implied. See the License for the
 * specific language governing permissions and limitations
 * under the License.
 */
package org.apache.fineract.inmemory.feature;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.function.BiConsumer;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import org.apache.fineract.inmemory.InMemoryLoanPlatform;
import org.apache.fineract.inmemory.LoanApplication;
import org.apache.fineract.inmemory.LoanProductDefinition;
import org.apache.fineract.inmemory.LoanProducts;
import org.apache.fineract.portfolio.common.domain.PeriodFrequencyType;
import org.apache.fineract.portfolio.loanaccount.domain.Loan;
import org.apache.fineract.portfolio.loanaccount.domain.LoanRepaymentScheduleInstallment;
import org.apache.fineract.portfolio.loanaccount.domain.LoanStatus;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransaction;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransactionType;
import org.apache.fineract.portfolio.loanaccount.loanschedule.data.LoanScheduleData;
import org.apache.fineract.portfolio.loanaccount.loanschedule.data.LoanSchedulePeriodData;
import org.apache.fineract.portfolio.loanproduct.domain.AmortizationMethod;
import org.apache.fineract.portfolio.loanproduct.domain.FutureInstallmentAllocationRule;
import org.apache.fineract.portfolio.loanproduct.domain.InterestCalculationPeriodMethod;
import org.apache.fineract.portfolio.loanproduct.domain.InterestMethod;
import org.apache.fineract.portfolio.loanproduct.domain.PaymentAllocationTransactionType;

/**
 * Runs one scenario of a Fineract end-to-end feature against the in-memory slice.
 *
 * Each step is matched against the step definitions of Fineract's end-to-end suite (fineract-e2e-tests-core,
 * a8ba79d19) that the slice can serve, and does what that step definition does through the in-memory platform. A step
 * with no match makes the scenario unsupported, not failed. Steps that check things outside the slice (business events,
 * journal entries, delinquency) are skipped. Accrual transactions are outside the slice: the runner leaves accrual rows
 * out of the expected and the actual transaction lists, and runs inline COB as interest recalculation only.
 */
public final class FeatureRunner {

    /** The scenario uses a step the slice cannot serve. */
    public static final class UnsupportedStep extends RuntimeException {

        private static final long serialVersionUID = 1L;

        public UnsupportedStep(final String message) {
            super(message);
        }
    }

    private static final DateTimeFormatter FORMATTER = DateTimeFormatter.ofPattern("dd MMMM yyyy", Locale.ENGLISH);

    private record Handler(Pattern pattern, BiConsumer<Matcher, FeatureFile.Step> action) {}

    private final List<Handler> handlers = new ArrayList<>();
    private final Map<String, LoanProductDefinition> productOverrides = new LinkedHashMap<>();
    private InMemoryLoanPlatform platform;
    private Long loanId;
    private LoanTransaction lastRepayment;

    private static final List<String> IGNORED = List.of("BusinessEvent", "Journal entries", "delinquency", "No new event",
            "Fraud flag", "event with type", "external event", "has the following new accrual data", "has no new accrual data",
            "Admin creates a client", "Installment level delinquency", "Loan Delinquency");

    public FeatureRunner() {
        on("Admin sets the business date to \"(.+)\"", (m, s) -> platform.setBusinessDate(date(m.group(1))));
        on("Admin set \"(\\w+)\" loan product \"(\\w+)\" transaction type to \"(\\w+)\" future installment allocation rule",
                (m, s) -> setFutureInstallmentAllocationRule(m.group(1), m.group(2), m.group(3)));
        on("Admin creates a fully customized loan with the following data:", (m, s) -> createLoan(s.table()));
        on("Admin successfully approves the loan on \"(.+)\" with \"(.+)\" amount and expected disbursement date on \"(.+)\"",
                (m, s) -> platform.loans.approve(loanId, date(m.group(1)), new BigDecimal(m.group(2)), date(m.group(3))));
        on("Admin successfully disburse the loan on \"(.+)\" with \"(.+)\" EUR transaction amount",
                (m, s) -> platform.loans.disburse(loanId, date(m.group(1)), new BigDecimal(m.group(2))));
        on("Customer makes \"(\\w+)\" repayment on \"(.+)\" with ([\\d.]+) EUR transaction amount",
                (m, s) -> lastRepayment = platform.loans.makeRepayment(loanId, LoanTransactionType.REPAYMENT, date(m.group(2)),
                        new BigDecimal(m.group(3))));
        on("Customer makes \"(\\w+)\" transaction with \"(\\w+)\" payment type on \"(.+)\" with ([\\d.]+) EUR transaction amount.*",
                (m, s) -> {
                    final LoanTransactionType type = repaymentType(m.group(1));
                    if ((type == LoanTransactionType.MERCHANT_ISSUED_REFUND || type == LoanTransactionType.PAYOUT_REFUND)
                            && !loan().getLoanProductRelatedDetail().getSupportedInterestRefundTypes().isEmpty()) {
                        throw new UnsupportedStep("interest refund on " + type + " is outside the slice");
                    }
                    lastRepayment = platform.loans.makeRepayment(loanId, type, date(m.group(3)), new BigDecimal(m.group(4)));
                });
        on("Customer undo \"(\\d+)\"th \"(.+)\" transaction made on \"(.+)\"",
                (m, s) -> platform.loans.undoTransaction(loanId, nth(Integer.parseInt(m.group(1)), m.group(2), date(m.group(3))).getId()));
        on("Customer undo \"(\\d+)\"th repayment on \"(.+)\"", (m, s) -> platform.loans.undoTransaction(loanId,
                nthOfType(Integer.parseInt(m.group(1)), LoanTransactionType.REPAYMENT).getId()));
        on("Admin creates a Loan re-aging transaction(?: by Loan external ID)? with the following data:", (m, s) -> reAge(s.table()));
        on("Admin successfully undo Loan re-aging transaction", (m, s) -> platform.loans.undoReAge(loanId));
        on("Admin creates a Loan re-amortization transaction on current business date",
                (m, s) -> platform.loans.reAmortize(loanId, null));
        on("Admin creates a Loan re-amortization transaction on current business date with reAmortizationInterestHandling \"(\\w+)\"",
                (m, s) -> platform.loans.reAmortize(loanId, m.group(1)));
        on("Admin successfully undo Loan re-amortization transaction", (m, s) -> platform.loans.undoReAmortize(loanId));
        on("Admin makes \"(\\w+)\" chargeback with ([\\d.]+) EUR transaction amount",
                (m, s) -> platform.loans.chargeback(loanId, lastRepayment.getId(), new BigDecimal(m.group(2))));
        on("Admin makes \"(\\w+)\" chargeback with ([\\d.]+) EUR transaction amount for Payment nr. ([\\d.]+)",
                (m, s) -> platform.loans.chargeback(loanId, repaymentNr((int) Double.parseDouble(m.group(3))).getId(),
                        new BigDecimal(m.group(2))));
        on("Admin makes Credit Balance Refund transaction on \"(.+)\" with ([\\d.]+) EUR transaction amount",
                (m, s) -> platform.loans.creditBalanceRefund(loanId, date(m.group(1)), new BigDecimal(m.group(2))));
        on("Admin does charge-off the loan on \"(.+)\"", (m, s) -> platform.loans.chargeOff(loanId, date(m.group(1))));
        on("Loan Pay-off is made on \"(.+)\"", (m, s) -> {
            final LocalDate onDate = date(m.group(1));
            final BigDecimal amount = platform.reads.payOffAmount(loan(), onDate);
            lastRepayment = platform.loans.makeRepayment(loanId, LoanTransactionType.REPAYMENT, onDate, amount);
        });
        on("Admin runs inline COB job for Loan", (m, s) -> platform.loans.runInterestRecalculationStep(loanId));
        on("Loan Repayment schedule has (\\d+) periods, with the following data for periods:",
                (m, s) -> checkSchedule(Integer.parseInt(m.group(1)), s.table()));
        on("Loan Repayment schedule has the following data in Total row:", (m, s) -> checkTotals(s.table()));
        on("Loan Transactions tab has the following data(?: without accruals)?:", (m, s) -> checkTransactions(s.table()));
        on("Loan status will be \"(\\w+)\"", (m, s) -> check("status", m.group(1), loan().getStatus().name()));
        on("Loan has ([\\d.]+) outstanding amount", (m, s) -> check("outstanding", number(m.group(1)), number(outstanding())));
        on("Loan has ([\\d.]+) overpaid amount", (m, s) -> {
            check("outstanding", number("0"), number(outstanding()));
            check("overpaid", number(m.group(1)), number(loan().getTotalOverpaidAsMoney().getAmount()));
        });
        on("Loan is closed with zero outstanding balance and it's all installments have obligations met", (m, s) -> {
            final boolean allMet = platform.reads.repaymentSchedule(loan()).getPeriods().stream()
                    .allMatch(p -> p.getDaysInPeriod() == null || p.getObligationsMetOnDate() != null);
            check("all installments have obligations met", "true", String.valueOf(allMet));
            check("outstanding", number("0"), number(outstanding()));
            check("status", LoanStatus.CLOSED_OBLIGATIONS_MET.name(), loan().getStatus().name());
        });
        on("Loan marked as charged-off on \"(.+)\"", (m, s) -> {
            check("charged off", "true", String.valueOf(loan().isChargedOff()));
            check("charged-off date", m.group(1), format(loan().getChargedOffOnDate()));
        });
    }

    private void on(final String regex, final BiConsumer<Matcher, FeatureFile.Step> action) {
        handlers.add(new Handler(Pattern.compile(regex), action));
    }

    /** Runs the scenario. Throws {@link UnsupportedStep} if a step cannot be served, or {@link AssertionError}. */
    public void run(final FeatureFile.Scenario scenario) {
        for (final FeatureFile.Step step : scenario.steps()) {
            if (IGNORED.stream().anyMatch(step.text()::contains)) {
                continue;
            }
            Handler match = null;
            Matcher matcher = null;
            for (final Handler handler : handlers) {
                final Matcher m = handler.pattern().matcher(step.text());
                if (m.matches()) {
                    match = handler;
                    matcher = m;
                }
            }
            if (match == null) {
                throw new UnsupportedStep(step.toString());
            }
            if (platform == null) {
                platform = InMemoryLoanPlatform.start(LocalDate.of(2024, 1, 1));
            }
            try {
                match.action().accept(matcher, step);
            } catch (AssertionError | UnsupportedStep e) {
                throw e;
            } catch (UnsupportedOperationException e) {
                throw new UnsupportedStep(step + ": " + e.getMessage());
            } catch (RuntimeException e) {
                final AssertionError error = new AssertionError("Step failed: " + step + ": " + e, e);
                throw error;
            }
        }
    }

    public void close() {
        if (platform != null) {
            platform.close();
        }
    }

    // ------------------------------------------------------------------ actions

    private void setFutureInstallmentAllocationRule(final String product, final String transactionType, final String rule) {
        final LoanProductDefinition definition = productOverrides.computeIfAbsent(product, this::definition);
        final PaymentAllocationTransactionType type = PaymentAllocationTransactionType.valueOf(transactionType);
        final LoanProductDefinition.PaymentRule existing = definition.paymentAllocation.get(type);
        if (existing == null) {
            throw new UnsupportedStep("product " + product + " has no " + transactionType + " allocation rule");
        }
        definition.paymentAllocation.put(type,
                new LoanProductDefinition.PaymentRule(FutureInstallmentAllocationRule.valueOf(rule), existing.order()));
    }

    private LoanProductDefinition definition(final String product) {
        if (!LoanProducts.has(product)) {
            throw new UnsupportedStep("no in-memory definition for product " + product);
        }
        return LoanProducts.get(product);
    }

    private void createLoan(final List<List<String>> table) {
        final List<String> header = table.get(0);
        final List<String> row = table.get(1);
        final Map<String, String> v = new LinkedHashMap<>();
        for (int i = 0; i < header.size(); i++) {
            v.put(header.get(i), row.get(i));
        }
        final String productName = v.get("LoanProduct");
        final LoanProductDefinition definition = productOverrides.containsKey(productName) ? productOverrides.get(productName)
                : definition(productName);
        definition.name = productName;
        if (!"ADVANCED_PAYMENT_ALLOCATION".equals(v.get("Payment strategy"))) {
            throw new UnsupportedStep("payment strategy " + v.get("Payment strategy") + " is outside the slice");
        }
        final LoanApplication application = new LoanApplication();
        application.product = productName;
        application.submittedOnDate = date(v.get("submitted on date"));
        application.expectedDisbursementDate = application.submittedOnDate;
        application.principal = new BigDecimal(v.get("with Principal"));
        application.interestRatePerPeriod = new BigDecimal(v.get("ANNUAL interest rate %"));
        application.interestType = InterestMethod.valueOf(v.get("interest type"));
        application.interestCalculationPeriodType = InterestCalculationPeriodMethod.valueOf(v.get("interest calculation period"));
        application.amortizationType = AmortizationMethod.valueOf(v.get("amortization type"));
        application.loanTermFrequency = Integer.valueOf(v.get("loanTermFrequency"));
        application.loanTermFrequencyType = PeriodFrequencyType.valueOf(v.get("loanTermFrequencyType"));
        application.repaymentEvery = Integer.valueOf(v.get("repaymentEvery"));
        application.repaymentFrequencyType = PeriodFrequencyType.valueOf(v.get("repaymentFrequencyType"));
        application.numberOfRepayments = Integer.valueOf(v.get("numberOfRepayments"));
        application.graceOnPrincipalPayment = Integer.valueOf(v.get("graceOnPrincipalPayment"));
        // The end-to-end step sets graceOnInterestPayment twice; the second value (the interest-free period) wins.
        application.graceOnInterestPayment = Integer.valueOf(v.get("interest free period"));
        application.maxOutstandingLoanBalance = new BigDecimal("10000");
        loanId = platform.loans.createLoan(platform.product(definition), application).getId();
    }

    private void reAge(final List<List<String>> table) {
        final Map<String, String> v = new LinkedHashMap<>();
        for (int i = 0; i < table.get(0).size(); i++) {
            v.put(table.get(0).get(i), table.get(1).get(i));
        }
        platform.loans.reAge(loanId, Integer.parseInt(v.get("frequencyNumber")), PeriodFrequencyType.valueOf(v.get("frequencyType")),
                date(v.get("startDate")), Integer.parseInt(v.get("numberOfInstallments")), v.get("reAgeInterestHandling"));
    }

    private static LoanTransactionType repaymentType(final String type) {
        return switch (type) {
            case "GOODWILL_CREDIT" -> LoanTransactionType.GOODWILL_CREDIT;
            case "MERCHANT_ISSUED_REFUND" -> LoanTransactionType.MERCHANT_ISSUED_REFUND;
            case "PAYOUT_REFUND" -> LoanTransactionType.PAYOUT_REFUND;
            case "REPAYMENT" -> LoanTransactionType.REPAYMENT;
            case "INTEREST_PAYMENT_WAIVER" -> LoanTransactionType.INTEREST_PAYMENT_WAIVER;
            default -> throw new UnsupportedStep("transaction type " + type);
        };
    }

    private LoanTransaction nth(final int n, final String typeName, final LocalDate date) {
        final List<LoanTransaction> matching = platform.reads.transactions(loan()).stream()
                .filter(t -> typeName.equals(org.apache.fineract.inmemory.InMemoryLoanReadService.typeName(t)))
                .filter(t -> t.getTransactionDate().isEqual(date)).collect(Collectors.toList());
        if (matching.size() < n) {
            throw new AssertionError("No " + n + "th " + typeName + " transaction on " + format(date));
        }
        return matching.get(n - 1);
    }

    private LoanTransaction nthOfType(final int n, final LoanTransactionType type) {
        final List<LoanTransaction> matching = platform.reads.transactions(loan()).stream().filter(t -> t.getTypeOf() == type)
                .collect(Collectors.toList());
        return matching.get(n - 1);
    }

    private LoanTransaction repaymentNr(final int n) {
        final List<LoanTransaction> repayments = platform.reads.transactions(loan()).stream()
                .filter(t -> t.getTypeOf() == LoanTransactionType.REPAYMENT).sorted((a, b) -> Long.compare(a.getId(), b.getId()))
                .collect(Collectors.toList());
        return repayments.get(n - 1);
    }

    // ------------------------------------------------------------------ checks

    private Loan loan() {
        return platform.loans.loan(loanId);
    }

    private BigDecimal outstanding() {
        return loan().getSummary().getTotalOutstanding();
    }

    private void checkSchedule(final int linesExpected, final List<List<String>> table) {
        final LoanScheduleData schedule = platform.reads.repaymentSchedule(loan());
        final List<String> header = table.get(0);
        final List<LoanSchedulePeriodData> periods = new ArrayList<>(schedule.getPeriods());
        final List<List<String>> actualAll = periods.stream().map(p -> scheduleRow(header, p)).collect(Collectors.toList());
        for (int i = 1; i < table.size(); i++) {
            final List<String> expected = table.get(i);
            final String dueDate = expected.get(2);
            final List<List<String>> candidates = new ArrayList<>();
            for (final LoanSchedulePeriodData p : periods) {
                if (dueDate.equals(format(p.getDueDate()))) {
                    candidates.add(scheduleRow(header, p));
                }
            }
            if (candidates.stream().noneMatch(expected::equals)) {
                throw new AssertionError("Repayment schedule line " + i + " differs.\n  expected: " + expected + "\n  actual:   "
                        + candidates + "\n  schedule: " + render(header, actualAll));
            }
        }
        final long linesActual = periods.stream().filter(p -> p.getPeriod() != null).count();
        check("number of schedule periods", String.valueOf(linesExpected), String.valueOf(linesActual));
    }

    private static String render(final List<String> header, final List<List<String>> rows) {
        final StringBuilder sb = new StringBuilder("\n    ").append(header);
        rows.forEach(r -> sb.append("\n    ").append(r));
        return sb.toString();
    }

    private List<String> scheduleRow(final List<String> header, final LoanSchedulePeriodData p) {
        final List<String> values = new ArrayList<>();
        for (final String column : header) {
            values.add(switch (column) {
                case "Nr" -> p.getPeriod() == null ? null : String.valueOf(p.getPeriod());
                case "Days" -> p.getDaysInPeriod() == null ? null : String.valueOf(p.getDaysInPeriod());
                case "Date" -> p.getDueDate() == null ? null : format(p.getDueDate());
                case "Paid date" -> p.getObligationsMetOnDate() == null ? null : format(p.getObligationsMetOnDate());
                case "Balance of loan" -> number(raw(p, "principalLoanBalanceOutstanding"));
                case "Principal due" -> number(raw(p, "principalDue"));
                case "Interest" -> number(raw(p, "interestDue"));
                case "Fees" -> number(raw(p, "feeChargesDue"));
                case "Penalties" -> number(raw(p, "penaltyChargesDue"));
                case "Due" -> number(raw(p, "totalDueForPeriod"));
                case "Paid" -> number(raw(p, "totalPaidForPeriod"));
                case "In advance" -> number(raw(p, "totalPaidInAdvanceForPeriod"));
                case "Late" -> number(raw(p, "totalPaidLateForPeriod"));
                case "Waived" -> number(raw(p, "totalWaivedForPeriod"));
                case "Outstanding" -> number(raw(p, "totalOutstandingForPeriod"));
                default -> throw new UnsupportedStep("schedule column " + column);
            });
        }
        return values;
    }

    /**
     * The value the API's JSON carries for a field of a schedule period. The JSON omits null fields, and the getters of
     * {@link LoanSchedulePeriodData} turn null into zero, so the runner reads the fields.
     */
    private static BigDecimal raw(final LoanSchedulePeriodData period, final String field) {
        try {
            final java.lang.reflect.Field f = LoanSchedulePeriodData.class.getDeclaredField(field);
            f.setAccessible(true);
            return (BigDecimal) f.get(period);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }

    private void checkTotals(final List<List<String>> table) {
        final LoanScheduleData schedule = platform.reads.repaymentSchedule(loan());
        double paid = 0.0;
        for (final LoanSchedulePeriodData p : schedule.getPeriods()) {
            if (p.getTotalPaidForPeriod() != null) {
                paid += p.getTotalPaidForPeriod().doubleValue();
            }
        }
        final BigDecimal paidTotal = new BigDecimal(paid).setScale(2, RoundingMode.HALF_DOWN);
        final List<String> header = table.get(0);
        final List<String> expected = table.get(1);
        for (int i = 0; i < header.size(); i++) {
            final BigDecimal actual = switch (header.get(i)) {
                case "Principal due" -> schedule.getTotalPrincipalExpected();
                case "Interest" -> schedule.getTotalInterestCharged();
                case "Fees" -> schedule.getTotalFeeChargesCharged();
                case "Penalties" -> schedule.getTotalPenaltyChargesCharged();
                case "Due" -> schedule.getTotalRepaymentExpected();
                case "Paid" -> paidTotal;
                case "In advance" -> schedule.getTotalPaidInAdvance();
                case "Late" -> schedule.getTotalPaidLate();
                case "Waived" -> schedule.getTotalWaived();
                case "Outstanding" -> schedule.getTotalOutstanding();
                default -> throw new UnsupportedStep("total column " + header.get(i));
            };
            check("total " + header.get(i), Double.valueOf(expected.get(i)).toString(), Double.valueOf(actual.doubleValue()).toString());
        }
    }

    private static boolean isAccrualRow(final String type) {
        return type != null && (type.equals("Accrual") || type.equals("Accrual Adjustment") || type.equals("Accrual Activity"));
    }

    private void checkTransactions(final List<List<String>> table) {
        final List<String> header = table.get(0);
        final int typeColumn = header.indexOf("Transaction Type");
        final List<List<String>> expectedRows = table.subList(1, table.size()).stream()
                .filter(r -> typeColumn < 0 || !isAccrualRow(r.get(typeColumn))).collect(Collectors.toList());
        final List<List<String>> actualRows = platform.reads.transactions(loan()).stream()
                .filter(t -> !isAccrualRow(org.apache.fineract.inmemory.InMemoryLoanReadService.typeName(t)))
                .map(t -> transactionRow(header, t)).collect(Collectors.toList());
        for (int i = 0; i < expectedRows.size(); i++) {
            if (!actualRows.contains(expectedRows.get(i))) {
                throw new AssertionError("Transaction line " + (i + 1) + " not found.\n  expected: " + expectedRows.get(i)
                        + "\n  actual: " + render(header, actualRows));
            }
        }
        check("number of transactions (accruals left out)", String.valueOf(expectedRows.size()), String.valueOf(actualRows.size()));
    }

    private List<String> transactionRow(final List<String> header, final LoanTransaction t) {
        final List<String> values = new ArrayList<>();
        for (final String column : header) {
            values.add(switch (column) {
                case "Transaction date" -> format(t.getTransactionDate());
                case "Transaction Type" -> org.apache.fineract.inmemory.InMemoryLoanReadService.typeName(t);
                case "Amount" -> number(zero(t.getAmount()));
                case "Principal" -> number(zero(t.getPrincipalPortion()));
                case "Interest" -> number(zero(t.getInterestPortion()));
                case "Fees" -> number(zero(t.getFeeChargesPortion()));
                case "Penalties" -> number(zero(t.getPenaltyChargesPortion()));
                case "Loan Balance" -> number(zero(t.getOutstandingLoanBalance()));
                case "Overpayment" -> number(zero(t.getOverPaymentPortion()));
                case "Reverted" -> String.valueOf(t.isManuallyAdjustedOrReversed());
                case "Replayed" -> String.valueOf(t.getLoanTransactionRelations().stream()
                        .anyMatch(r -> "REPLAYED".equals(r.getRelationType().name())));
                default -> throw new UnsupportedStep("transaction column " + column);
            });
        }
        return values;
    }

    private static BigDecimal zero(final BigDecimal value) {
        return value == null ? BigDecimal.ZERO : value;
    }

    private static void check(final String what, final String expected, final String actual) {
        if (!Objects.equals(expected, actual)) {
            throw new AssertionError(what + ": expected " + expected + " but was " + actual);
        }
    }

    /** As the end-to-end suite's {@code Utils.DoubleFormatter}. */
    static String number(final BigDecimal value) {
        if (value == null) {
            return null;
        }
        final double d = value.doubleValue();
        final boolean whole = d % 1.0 == 0;
        String result = whole ? String.format(Locale.ROOT, "%.1f", d) : String.format(Locale.ROOT, "%.2f", d);
        if (!whole && result.endsWith("0")) {
            result = result.substring(0, result.length() - 1);
        }
        return result;
    }

    static String number(final String value) {
        return number(new BigDecimal(value));
    }

    /** Dates as the API parses them with {@code dd MMMM yyyy}: case-insensitive, one or two digits for the day. */
    private static final DateTimeFormatter PARSER = new java.time.format.DateTimeFormatterBuilder().parseCaseInsensitive()
            .parseLenient().appendPattern("d MMMM yyyy").toFormatter(Locale.ENGLISH);

    static LocalDate date(final String text) {
        return LocalDate.parse(text, PARSER);
    }

    static String format(final LocalDate date) {
        return date == null ? null : date.format(FORMATTER);
    }
}

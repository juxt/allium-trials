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
package org.apache.fineract.inmemory;

import static org.apache.fineract.inmemory.LoanProductDefinition.PEN_FEE_INT_PRI;
import static org.apache.fineract.inmemory.LoanProductDefinition.PEN_FEE_PRI_INT;

import java.math.BigDecimal;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.apache.fineract.portfolio.common.domain.DaysInMonthType;
import org.apache.fineract.portfolio.common.domain.DaysInYearType;
import org.apache.fineract.portfolio.common.domain.PeriodFrequencyType;
import org.apache.fineract.portfolio.loanaccount.domain.LoanChargeOffBehaviour;
import org.apache.fineract.portfolio.loanaccount.domain.transactionprocessor.impl.AdvancedPaymentScheduleTransactionProcessor;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.LoanScheduleProcessingType;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.LoanScheduleType;
import org.apache.fineract.portfolio.loanproduct.domain.AllocationType;
import org.apache.fineract.portfolio.loanproduct.domain.CreditAllocationTransactionType;
import org.apache.fineract.portfolio.loanproduct.domain.FutureInstallmentAllocationRule;
import org.apache.fineract.portfolio.loanproduct.domain.InterestCalculationPeriodMethod;
import org.apache.fineract.portfolio.loanproduct.domain.LoanSupportedInterestRefundTypes;
import org.apache.fineract.portfolio.loanproduct.domain.PaymentAllocationTransactionType;
import org.apache.fineract.portfolio.loanproduct.domain.PaymentAllocationType;
import org.apache.fineract.portfolio.loanproduct.domain.RepaymentStartDateType;

/**
 * The loan products of Fineract's end-to-end test suite, ported from {@code LoanProductsRequestFactory} and
 * {@code LoanProductGlobalInitializerStep} (fineract-e2e-tests, a8ba79d19). Each name is the end-to-end product name.
 * The values are those the end-to-end suite sends to {@code POST /loanproducts}; account mappings are left out,
 * because accounting is outside the slice.
 */
public final class LoanProducts {

    private LoanProducts() {}

    private static final String ADVANCED = AdvancedPaymentScheduleTransactionProcessor.ADVANCED_PAYMENT_ALLOCATION_STRATEGY;

    /** {@code defaultLoanProductsRequestLP2()}: zero interest, 3 x 15 days, 25% down payment paid automatically. */
    public static LoanProductDefinition lp2() {
        final LoanProductDefinition p = new LoanProductDefinition();
        p.installmentAmountInMultiplesOf = 1;
        p.numberOfRepayments = 3;
        p.repaymentEvery = 15;
        p.repaymentFrequencyType = PeriodFrequencyType.DAYS;
        p.interestRatePerPeriod = BigDecimal.ZERO;
        p.maxInterestRatePerPeriod = BigDecimal.ZERO;
        p.interestRateFrequencyType = PeriodFrequencyType.MONTHS;
        p.interestCalculationPeriodType = InterestCalculationPeriodMethod.SAME_AS_REPAYMENT_PERIOD;
        p.transactionProcessingStrategyCode = "mifos-standard-strategy";
        p.daysInYearType = DaysInYearType.ACTUAL;
        p.daysInMonthType = DaysInMonthType.ACTUAL;
        p.multiDisburseLoan = true;
        p.allowPartialPeriodInterestCalculation = true;
        p.disallowExpectedDisbursements = true;
        p.allowApprovedDisbursedAmountsOverApplied = true;
        p.overAppliedCalculationType = "percentage";
        p.overAppliedNumber = 50;
        p.enableDownPayment = true;
        p.enableAutoRepaymentForDownPayment = true;
        p.disbursedAmountPercentageForDownPayment = new BigDecimal("25");
        p.repaymentStartDateType = RepaymentStartDateType.DISBURSEMENT_DATE;
        return p;
    }

    /** {@code defaultLoanProductsRequestLP2Emi()}: progressive, 12% a year, 4 x 15 days, interest daily, no down payment. */
    public static LoanProductDefinition lp2Emi() {
        final LoanProductDefinition p = new LoanProductDefinition();
        p.loanScheduleType = LoanScheduleType.PROGRESSIVE;
        p.transactionProcessingStrategyCode = ADVANCED;
        p.installmentAmountInMultiplesOf = null;
        p.numberOfRepayments = 4;
        p.repaymentEvery = 15;
        p.repaymentFrequencyType = PeriodFrequencyType.DAYS;
        p.interestRatePerPeriod = new BigDecimal("12");
        p.maxInterestRatePerPeriod = new BigDecimal("90");
        p.interestRateFrequencyType = PeriodFrequencyType.YEARS;
        p.interestCalculationPeriodType = InterestCalculationPeriodMethod.DAILY;
        p.daysInYearType = DaysInYearType.ACTUAL;
        p.daysInMonthType = DaysInMonthType.ACTUAL;
        p.multiDisburseLoan = false;
        p.allowPartialPeriodInterestCalculation = false;
        p.disallowExpectedDisbursements = false;
        p.allowApprovedDisbursedAmountsOverApplied = false;
        p.overAppliedCalculationType = null;
        p.overAppliedNumber = null;
        p.enableDownPayment = false;
        p.enableAutoRepaymentForDownPayment = false;
        p.repaymentStartDateType = RepaymentStartDateType.DISBURSEMENT_DATE;
        return p;
    }

    /** {@code defaultLoanProductsRequestLP2InterestDailyRecalculation()}: 9.99% a year, 3 x 1 month, recalculation daily. */
    public static LoanProductDefinition lp2InterestDailyRecalculation() {
        final LoanProductDefinition p = new LoanProductDefinition();
        p.loanScheduleType = LoanScheduleType.PROGRESSIVE;
        p.loanScheduleProcessingType = LoanScheduleProcessingType.HORIZONTAL;
        p.transactionProcessingStrategyCode = ADVANCED;
        p.installmentAmountInMultiplesOf = null;
        p.principal = new BigDecimal("40");
        p.numberOfRepayments = 3;
        p.repaymentEvery = 1;
        p.repaymentFrequencyType = PeriodFrequencyType.MONTHS;
        p.interestRatePerPeriod = new BigDecimal("9.99");
        p.maxInterestRatePerPeriod = new BigDecimal("50");
        p.interestRateFrequencyType = PeriodFrequencyType.YEARS;
        p.interestCalculationPeriodType = InterestCalculationPeriodMethod.DAILY;
        p.daysInYearType = DaysInYearType.DAYS_360;
        p.daysInMonthType = DaysInMonthType.DAYS_30;
        p.multiDisburseLoan = true;
        p.allowPartialPeriodInterestCalculation = false;
        p.disallowExpectedDisbursements = true;
        p.allowApprovedDisbursedAmountsOverApplied = true;
        p.overAppliedCalculationType = "flat";
        p.overAppliedNumber = 10000;
        p.enableDownPayment = false;
        p.enableAutoRepaymentForDownPayment = false;
        p.enableInstallmentLevelDelinquency = true;
        p.repaymentStartDateType = RepaymentStartDateType.SUBMITTED_ON_DATE;
        p.isInterestRecalculationEnabled = true;
        p.preClosureInterestCalculationStrategy = 1;
        p.rescheduleStrategyMethod = 4;
        p.interestRecalculationCompoundingMethod = 0;
        p.recalculationRestFrequencyType = 2;
        p.recalculationRestFrequencyInterval = 1;
        return p;
    }

    private static LoanProductDefinition recalculationDaily(final LoanProductDefinition p) {
        p.isInterestRecalculationEnabled = true;
        p.preClosureInterestCalculationStrategy = 1;
        p.rescheduleStrategyMethod = 4;
        p.interestRecalculationCompoundingMethod = 0;
        p.recalculationRestFrequencyType = 2;
        p.recalculationRestFrequencyInterval = 1;
        return p;
    }

    private static final Map<String, LoanProductDefinition> CATALOGUE = new LinkedHashMap<>();

    private static void add(final String name, final LoanProductDefinition definition) {
        definition.name = name;
        CATALOGUE.put(name, definition);
    }

    static {
        LoanProductDefinition p;

        p = lp2();
        p.transactionProcessingStrategyCode = ADVANCED;
        p.loanScheduleType = LoanScheduleType.PROGRESSIVE;
        p.standardPaymentRules(PEN_FEE_PRI_INT);
        add("LP2_DOWNPAYMENT_AUTO_ADVANCED_PAYMENT_ALLOCATION", p);

        p = lp2();
        p.transactionProcessingStrategyCode = ADVANCED;
        p.loanScheduleType = LoanScheduleType.PROGRESSIVE;
        p.loanScheduleProcessingType = LoanScheduleProcessingType.HORIZONTAL;
        p.enableAutoRepaymentForDownPayment = false;
        p.installmentAmountInMultiplesOf = null;
        p.standardPaymentRules(PEN_FEE_PRI_INT);
        add("LP2_DOWNPAYMENT_ADV_PMT_ALLOC_PROGRESSIVE_LOAN_SCHEDULE_HORIZONTAL", p);

        p = lp2();
        p.transactionProcessingStrategyCode = ADVANCED;
        p.loanScheduleType = LoanScheduleType.PROGRESSIVE;
        p.loanScheduleProcessingType = LoanScheduleProcessingType.HORIZONTAL;
        p.enableDownPayment = false;
        p.enableAutoRepaymentForDownPayment = false;
        p.installmentAmountInMultiplesOf = null;
        p.standardPaymentRules(PEN_FEE_PRI_INT);
        add("LP2_ADVANCED_PAYMENT_ALLOCATION_PROGRESSIVE_LOAN_SCHEDULE", p);

        p = lp2Emi();
        p.daysInYearType = DaysInYearType.DAYS_360;
        p.daysInMonthType = DaysInMonthType.DAYS_30;
        p.standardPaymentRules(PEN_FEE_PRI_INT);
        add("LP2_ADV_PYMNT_INTEREST_DAILY_EMI_360_30", p);

        p = recalculationDaily(lp2Emi());
        p.daysInYearType = DaysInYearType.DAYS_360;
        p.daysInMonthType = DaysInMonthType.DAYS_30;
        p.standardPaymentRules(PEN_FEE_PRI_INT);
        add("LP2_ADV_PYMNT_INTEREST_DAILY_EMI_360_30_INTEREST_RECALCULATION_DAILY_TILL_PRECLOSE", p);

        p = recalculationDaily(lp2Emi());
        p.daysInYearType = DaysInYearType.DAYS_360;
        p.daysInMonthType = DaysInMonthType.DAYS_30;
        p.standardPaymentRules(PEN_FEE_INT_PRI);
        add("LP2_ADV_PYMNT_INTEREST_DAILY_EMI_360_30_INTEREST_RECALCULATION_DAILY_TILL_PRECLOSE_PMT_ALLOC_1", p);

        p = recalculationDaily(lp2Emi());
        p.daysInYearType = DaysInYearType.DAYS_360;
        p.daysInMonthType = DaysInMonthType.DAYS_30;
        p.paymentAllocation.clear();
        p.payment(PaymentAllocationTransactionType.DEFAULT, FutureInstallmentAllocationRule.LAST_INSTALLMENT);
        add("LP2_ADV_PYMNT_INTEREST_DAILY_EMI_360_30_IR_DAILY_TILL_PRECLOSE_LAST_INSTALLMENT_STRATEGY", p);

        p = recalculationDaily(lp2Emi());
        p.daysInYearType = DaysInYearType.DAYS_360;
        p.daysInMonthType = DaysInMonthType.DAYS_30;
        p.chargeOffBehaviour = LoanChargeOffBehaviour.ZERO_INTEREST;
        p.standardPaymentRules(PEN_FEE_PRI_INT);
        add("LP2_ADV_PYMNT_INTEREST_DAILY_INTEREST_RECALCULATION_ZERO_INTEREST_CHARGE_OFF", p);

        p = recalculationDaily(lp2Emi());
        p.daysInYearType = DaysInYearType.DAYS_360;
        p.daysInMonthType = DaysInMonthType.DAYS_30;
        p.chargeOffBehaviour = LoanChargeOffBehaviour.ACCELERATE_MATURITY;
        p.standardPaymentRules(PEN_FEE_PRI_INT);
        add("LP2_ADV_PYMNT_INTEREST_DAILY_INTEREST_RECALCULATION_ACCELERATE_MATURITY_CHARGE_OFF_BEHAVIOUR", p);

        p = recalculationDaily(lp2Emi());
        p.daysInYearType = DaysInYearType.DAYS_360;
        p.daysInMonthType = DaysInMonthType.DAYS_30;
        p.standardPaymentRules(PEN_FEE_PRI_INT);
        p.creditAllocation.put(CreditAllocationTransactionType.CHARGEBACK,
                List.of(AllocationType.INTEREST, AllocationType.PENALTY, AllocationType.FEE, AllocationType.PRINCIPAL));
        add("LP2_ADV_PYMNT_INTEREST_DAILY_INTEREST_RECALC_EMI_360_30_CHARGEBACK_INTEREST_PENALTY_FEE_PRINCIPAL", p);

        p = lp2InterestDailyRecalculation();
        p.supportedInterestRefundTypes.addAll(
                List.of(LoanSupportedInterestRefundTypes.MERCHANT_ISSUED_REFUND, LoanSupportedInterestRefundTypes.PAYOUT_REFUND));
        p.enableAccrualActivityPosting = true;
        p.paymentAllocation.clear();
        p.payment(PaymentAllocationTransactionType.DEFAULT, FutureInstallmentAllocationRule.NEXT_INSTALLMENT,
                List.of(PaymentAllocationType.PAST_DUE_INTEREST, PaymentAllocationType.PAST_DUE_PRINCIPAL,
                        PaymentAllocationType.PAST_DUE_PENALTY, PaymentAllocationType.PAST_DUE_FEE, PaymentAllocationType.DUE_INTEREST,
                        PaymentAllocationType.DUE_PRINCIPAL, PaymentAllocationType.DUE_PENALTY, PaymentAllocationType.DUE_FEE,
                        PaymentAllocationType.IN_ADVANCE_INTEREST, PaymentAllocationType.IN_ADVANCE_PRINCIPAL,
                        PaymentAllocationType.IN_ADVANCE_PENALTY, PaymentAllocationType.IN_ADVANCE_FEE));
        p.payment(PaymentAllocationTransactionType.GOODWILL_CREDIT, FutureInstallmentAllocationRule.REAMORTIZATION);
        p.payment(PaymentAllocationTransactionType.MERCHANT_ISSUED_REFUND, FutureInstallmentAllocationRule.LAST_INSTALLMENT);
        p.payment(PaymentAllocationTransactionType.PAYOUT_REFUND, FutureInstallmentAllocationRule.NEXT_INSTALLMENT);
        add("LP2_ADV_CUSTOM_PMT_ALLOC_PROGRESSIVE_LOAN_SCHEDULE_HORIZONTAL", p);
    }

    /** A fresh copy of the named product definition. */
    public static LoanProductDefinition get(final String name) {
        final LoanProductDefinition definition = CATALOGUE.get(name);
        if (definition == null) {
            throw new IllegalArgumentException("No in-memory definition for loan product " + name);
        }
        return definition.copy();
    }

    public static boolean has(final String name) {
        return CATALOGUE.containsKey(name);
    }
}

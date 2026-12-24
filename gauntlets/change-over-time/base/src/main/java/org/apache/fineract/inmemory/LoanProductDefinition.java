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

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.apache.fineract.accounting.common.AccountingRuleType;
import org.apache.fineract.infrastructure.core.domain.ExternalId;
import org.apache.fineract.organisation.monetary.domain.MonetaryCurrency;
import org.apache.fineract.portfolio.common.domain.DaysInMonthType;
import org.apache.fineract.portfolio.common.domain.DaysInYearCustomStrategyType;
import org.apache.fineract.portfolio.common.domain.DaysInYearType;
import org.apache.fineract.portfolio.common.domain.PeriodFrequencyType;
import org.apache.fineract.portfolio.loanaccount.domain.LoanChargeOffBehaviour;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.LoanScheduleProcessingType;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.LoanScheduleType;
import org.apache.fineract.portfolio.loanproduct.domain.AllocationType;
import org.apache.fineract.portfolio.loanproduct.domain.AmortizationMethod;
import org.apache.fineract.portfolio.loanproduct.domain.CreditAllocationTransactionType;
import org.apache.fineract.portfolio.loanproduct.domain.FutureInstallmentAllocationRule;
import org.apache.fineract.portfolio.loanproduct.domain.InterestCalculationPeriodMethod;
import org.apache.fineract.portfolio.loanproduct.domain.InterestMethod;
import org.apache.fineract.portfolio.loanproduct.domain.LoanProduct;
import org.apache.fineract.portfolio.loanproduct.domain.LoanProductConfigurableAttributes;
import org.apache.fineract.portfolio.loanproduct.domain.LoanProductCreditAllocationRule;
import org.apache.fineract.portfolio.loanproduct.domain.LoanProductInterestRecalculationDetails;
import org.apache.fineract.portfolio.loanproduct.domain.LoanProductPaymentAllocationRule;
import org.apache.fineract.portfolio.loanproduct.domain.LoanSupportedInterestRefundTypes;
import org.apache.fineract.portfolio.loanproduct.domain.PaymentAllocationTransactionType;
import org.apache.fineract.portfolio.loanproduct.domain.PaymentAllocationType;
import org.apache.fineract.portfolio.loanproduct.domain.RepaymentStartDateType;

/**
 * A loan product, described by the fields of Fineract's create-product request ({@code POST /loanproducts}).
 *
 * The in-memory slice has no product API. Products are built from these definitions instead. {@link LoanProducts} holds
 * the definitions the end-to-end tests use. Field names follow the request; {@link #build(Long)} calls the same
 * {@link LoanProduct} constructor that Fineract's product assembler calls.
 */
public final class LoanProductDefinition implements Cloneable {

    public String name;
    public String currencyCode = "EUR";
    public int digitsAfterDecimal = 2;
    public Integer inMultiplesOf = 0;
    public Integer installmentAmountInMultiplesOf;
    public BigDecimal principal = new BigDecimal("1000");
    public BigDecimal minPrincipal = BigDecimal.ONE;
    public BigDecimal maxPrincipal = new BigDecimal("10000");
    public Integer numberOfRepayments = 3;
    public Integer minNumberOfRepayments = 1;
    public Integer maxNumberOfRepayments = 30;
    public Integer repaymentEvery = 15;
    public PeriodFrequencyType repaymentFrequencyType = PeriodFrequencyType.DAYS;
    public BigDecimal interestRatePerPeriod = BigDecimal.ZERO;
    public BigDecimal minInterestRatePerPeriod = BigDecimal.ZERO;
    public BigDecimal maxInterestRatePerPeriod = BigDecimal.ZERO;
    public PeriodFrequencyType interestRateFrequencyType = PeriodFrequencyType.MONTHS;
    public InterestMethod interestType = InterestMethod.DECLINING_BALANCE;
    public InterestCalculationPeriodMethod interestCalculationPeriodType = InterestCalculationPeriodMethod.SAME_AS_REPAYMENT_PERIOD;
    public boolean allowPartialPeriodInterestCalculation = true;
    public AmortizationMethod amortizationType = AmortizationMethod.EQUAL_INSTALLMENTS;
    public boolean isEqualAmortization = false;
    public DaysInYearType daysInYearType = DaysInYearType.ACTUAL;
    public DaysInMonthType daysInMonthType = DaysInMonthType.ACTUAL;
    public DaysInYearCustomStrategyType daysInYearCustomStrategy;
    public boolean canDefineInstallmentAmount = true;
    public Integer graceOnArrearsAgeing = 3;
    public Integer overdueDaysForNPA = 179;
    public BigDecimal principalThresholdForLastInstallment = new BigDecimal("50");
    public boolean multiDisburseLoan = true;
    public Integer maxTrancheCount = 10;
    public BigDecimal outstandingLoanBalance = new BigDecimal("10000");
    public boolean disallowExpectedDisbursements = true;
    public boolean allowApprovedDisbursedAmountsOverApplied = true;
    public String overAppliedCalculationType = "percentage";
    public Integer overAppliedNumber = 50;
    public boolean enableDownPayment = true;
    public boolean enableAutoRepaymentForDownPayment = true;
    public BigDecimal disbursedAmountPercentageForDownPayment = new BigDecimal("25");
    public RepaymentStartDateType repaymentStartDateType = RepaymentStartDateType.DISBURSEMENT_DATE;
    public boolean enableInstallmentLevelDelinquency = false;
    public String transactionProcessingStrategyCode = "mifos-standard-strategy";
    public LoanScheduleType loanScheduleType = LoanScheduleType.CUMULATIVE;
    public LoanScheduleProcessingType loanScheduleProcessingType = LoanScheduleProcessingType.HORIZONTAL;
    public Integer fixedLength;
    public boolean enableAccrualActivityPosting = false;
    public List<LoanSupportedInterestRefundTypes> supportedInterestRefundTypes = new ArrayList<>();
    public LoanChargeOffBehaviour chargeOffBehaviour = LoanChargeOffBehaviour.REGULAR;
    public boolean interestRecognitionOnDisbursementDate = false;
    public AccountingRuleType accountingRule = AccountingRuleType.ACCRUAL_PERIODIC;

    public boolean isInterestRecalculationEnabled = false;
    public Integer interestRecalculationCompoundingMethod = 0;
    public Integer rescheduleStrategyMethod = 4;
    public Integer recalculationRestFrequencyType = 2;
    public Integer recalculationRestFrequencyInterval = 1;
    public Integer preClosureInterestCalculationStrategy = 1;
    public boolean isArrearsBasedOnOriginalSchedule = false;
    public boolean disallowInterestCalculationOnPastDue = false;

    /** Payment allocation rules, by transaction type, in order. */
    public Map<PaymentAllocationTransactionType, PaymentRule> paymentAllocation = new LinkedHashMap<>();
    /** Credit allocation rules, by transaction type. */
    public Map<CreditAllocationTransactionType, List<AllocationType>> creditAllocation = new LinkedHashMap<>();

    public record PaymentRule(FutureInstallmentAllocationRule futureInstallmentAllocationRule, List<PaymentAllocationType> order) {}

    /** The allocation order Fineract's end-to-end tests use by default: penalty, fee, principal, interest. */
    public static final List<PaymentAllocationType> PEN_FEE_PRI_INT = List.of(PaymentAllocationType.PAST_DUE_PENALTY,
            PaymentAllocationType.PAST_DUE_FEE, PaymentAllocationType.PAST_DUE_PRINCIPAL, PaymentAllocationType.PAST_DUE_INTEREST,
            PaymentAllocationType.DUE_PENALTY, PaymentAllocationType.DUE_FEE, PaymentAllocationType.DUE_PRINCIPAL,
            PaymentAllocationType.DUE_INTEREST, PaymentAllocationType.IN_ADVANCE_PENALTY, PaymentAllocationType.IN_ADVANCE_FEE,
            PaymentAllocationType.IN_ADVANCE_PRINCIPAL, PaymentAllocationType.IN_ADVANCE_INTEREST);

    /** Penalty, fee, interest, principal. */
    public static final List<PaymentAllocationType> PEN_FEE_INT_PRI = List.of(PaymentAllocationType.PAST_DUE_PENALTY,
            PaymentAllocationType.PAST_DUE_FEE, PaymentAllocationType.PAST_DUE_INTEREST, PaymentAllocationType.PAST_DUE_PRINCIPAL,
            PaymentAllocationType.DUE_PENALTY, PaymentAllocationType.DUE_FEE, PaymentAllocationType.DUE_INTEREST,
            PaymentAllocationType.DUE_PRINCIPAL, PaymentAllocationType.IN_ADVANCE_PENALTY, PaymentAllocationType.IN_ADVANCE_FEE,
            PaymentAllocationType.IN_ADVANCE_INTEREST, PaymentAllocationType.IN_ADVANCE_PRINCIPAL);

    public LoanProductDefinition payment(final PaymentAllocationTransactionType type, final FutureInstallmentAllocationRule rule) {
        paymentAllocation.put(type, new PaymentRule(rule, PEN_FEE_PRI_INT));
        return this;
    }

    public LoanProductDefinition payment(final PaymentAllocationTransactionType type, final FutureInstallmentAllocationRule rule,
            final List<PaymentAllocationType> order) {
        paymentAllocation.put(type, new PaymentRule(rule, order));
        return this;
    }

    /** The four payment rules most end-to-end products use. */
    public LoanProductDefinition standardPaymentRules(final List<PaymentAllocationType> order) {
        paymentAllocation.clear();
        payment(PaymentAllocationTransactionType.DEFAULT, FutureInstallmentAllocationRule.NEXT_INSTALLMENT, order);
        payment(PaymentAllocationTransactionType.GOODWILL_CREDIT, FutureInstallmentAllocationRule.LAST_INSTALLMENT, order);
        payment(PaymentAllocationTransactionType.MERCHANT_ISSUED_REFUND, FutureInstallmentAllocationRule.REAMORTIZATION, order);
        payment(PaymentAllocationTransactionType.PAYOUT_REFUND, FutureInstallmentAllocationRule.NEXT_INSTALLMENT, order);
        return this;
    }

    public LoanProductDefinition named(final String newName) {
        final LoanProductDefinition copy = copy();
        copy.name = newName;
        return copy;
    }

    public LoanProductDefinition copy() {
        try {
            final LoanProductDefinition copy = (LoanProductDefinition) super.clone();
            copy.supportedInterestRefundTypes = new ArrayList<>(supportedInterestRefundTypes);
            copy.paymentAllocation = new LinkedHashMap<>(paymentAllocation);
            copy.creditAllocation = new LinkedHashMap<>(creditAllocation);
            return copy;
        } catch (CloneNotSupportedException e) {
            throw new IllegalStateException(e);
        }
    }

    public LoanProduct build(final Long id) {
        final MonetaryCurrency currency = new MonetaryCurrency(currencyCode, digitsAfterDecimal, inMultiplesOf);
        final List<LoanProductPaymentAllocationRule> paymentRules = new ArrayList<>();
        paymentAllocation.forEach((type, rule) -> paymentRules
                .add(new LoanProductPaymentAllocationRule(null, type, new ArrayList<>(rule.order()), rule.futureInstallmentAllocationRule())));
        final List<LoanProductCreditAllocationRule> creditRules = new ArrayList<>();
        creditAllocation.forEach((type, order) -> creditRules.add(new LoanProductCreditAllocationRule(null, type, new ArrayList<>(order))));

        LoanProductInterestRecalculationDetails recalculationDetails = null;
        if (isInterestRecalculationEnabled) {
            recalculationDetails = new LoanProductInterestRecalculationDetails(interestRecalculationCompoundingMethod,
                    rescheduleStrategyMethod, recalculationRestFrequencyType, recalculationRestFrequencyInterval, null, null, null, null,
                    null, null, null, null, isArrearsBasedOnOriginalSchedule, preClosureInterestCalculationStrategy, false, false,
                    disallowInterestCalculationOnPastDue);
        }
        final BigDecimal annualRate = new org.apache.fineract.portfolio.loanaccount.loanschedule.domain.AprCalculator().calculateFrom(
                interestRateFrequencyType, interestRatePerPeriod, numberOfRepayments, repaymentEvery, repaymentFrequencyType,
                daysInYearType);

        final LoanProduct product = new LoanProduct(null, transactionProcessingStrategyCode, paymentRules, creditRules, name, name, name,
                currency, principal, minPrincipal, maxPrincipal, interestRatePerPeriod, minInterestRatePerPeriod,
                maxInterestRatePerPeriod, interestRateFrequencyType, annualRate, interestType, interestCalculationPeriodType,
                allowPartialPeriodInterestCalculation, repaymentEvery, repaymentFrequencyType, numberOfRepayments,
                minNumberOfRepayments, maxNumberOfRepayments, null, null, null, null, amortizationType, null, new ArrayList<>(),
                accountingRule, false, null, null, ExternalId.empty(), false, new HashSet<>(), multiDisburseLoan,
                multiDisburseLoan ? maxTrancheCount : null, multiDisburseLoan ? outstandingLoanBalance : null, graceOnArrearsAgeing,
                overdueDaysForNPA, daysInMonthType, daysInYearType, isInterestRecalculationEnabled, recalculationDetails, null, false,
                null, principalThresholdForLastInstallment, false, canDefineInstallmentAmount, installmentAmountInMultiplesOf,
                LoanProductConfigurableAttributes.populateDefaultsForConfigurableAttributes(), false, null, null, null, null, null,
                false, false, null, null, false, false, isEqualAmortization, new ArrayList<>(), null, disallowExpectedDisbursements,
                allowApprovedDisbursedAmountsOverApplied, overAppliedCalculationType, overAppliedNumber, null, null,
                enableDownPayment, enableDownPayment ? disbursedAmountPercentageForDownPayment : null,
                enableDownPayment && enableAutoRepaymentForDownPayment, repaymentStartDateType, enableInstallmentLevelDelinquency,
                loanScheduleType, loanScheduleProcessingType, fixedLength, enableAccrualActivityPosting,
                new ArrayList<>(supportedInterestRefundTypes), chargeOffBehaviour, interestRecognitionOnDisbursementDate,
                daysInYearCustomStrategy, false, null, null, null, false, null, null, null, false, false);
        if (id != null) {
            InMemoryStore.setField(org.apache.fineract.infrastructure.core.domain.AbstractPersistableCustom.class, product, "id", id);
        }
        return product;
    }
}

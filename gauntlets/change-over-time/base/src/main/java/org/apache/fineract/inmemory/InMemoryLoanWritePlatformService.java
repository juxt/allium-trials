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
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.stream.Collectors;
import org.apache.fineract.infrastructure.core.api.JsonCommand;
import org.apache.fineract.infrastructure.core.domain.ExternalId;
import org.apache.fineract.infrastructure.core.exception.GeneralPlatformDomainRuleException;
import org.apache.fineract.infrastructure.core.serialization.FromJsonHelper;
import org.apache.fineract.infrastructure.core.service.DateUtils;
import org.apache.fineract.organisation.monetary.domain.Money;
import org.apache.fineract.portfolio.loanaccount.data.ScheduleGeneratorDTO;
import org.apache.fineract.portfolio.loanaccount.domain.Loan;
import org.apache.fineract.portfolio.loanaccount.domain.LoanCreditAllocationRule;
import org.apache.fineract.portfolio.loanaccount.domain.LoanDisbursementDetails;
import org.apache.fineract.portfolio.loanaccount.domain.LoanEvent;
import org.apache.fineract.portfolio.loanaccount.domain.LoanLifecycleStateMachine;
import org.apache.fineract.portfolio.loanaccount.domain.LoanPaymentAllocationRule;
import org.apache.fineract.portfolio.loanaccount.domain.LoanStatus;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransaction;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransactionRelation;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransactionRelationTypeEnum;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransactionType;
import org.apache.fineract.portfolio.loanaccount.domain.transactionprocessor.MoneyHolder;
import org.apache.fineract.portfolio.loanaccount.domain.transactionprocessor.TransactionCtx;
import org.apache.fineract.portfolio.loanaccount.domain.transactionprocessor.impl.AdvancedPaymentScheduleTransactionProcessor;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.LoanApplicationTerms;
import org.apache.fineract.portfolio.loanaccount.service.LoanDisbursementService;
import org.apache.fineract.portfolio.loanaccount.service.LoanDownPaymentHandlerService;
import org.apache.fineract.portfolio.loanaccount.service.LoanRefundService;
import org.apache.fineract.portfolio.loanaccount.service.LoanScheduleService;
import org.apache.fineract.portfolio.loanaccount.service.LoanTransactionProcessingService;
import org.apache.fineract.portfolio.loanaccount.service.LoanUtilService;
import org.apache.fineract.portfolio.loanaccount.service.ReprocessLoanTransactionsService;
import org.apache.fineract.portfolio.loanaccount.service.LoanBalanceService;
import org.apache.fineract.portfolio.loanaccount.service.reaging.LoanReAgingService;
import org.apache.fineract.portfolio.loanaccount.service.reamortization.LoanReAmortizationService;
import org.apache.fineract.portfolio.loanproduct.domain.LoanProduct;
import org.apache.fineract.portfolio.loanproduct.domain.LoanProductRelatedDetail;
import org.apache.fineract.portfolio.loanaccount.domain.LoanRepaymentScheduleTransactionProcessorFactory;
import org.apache.fineract.portfolio.loanaccount.service.schedule.LoanScheduleComponent;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.AprCalculator;
import org.apache.fineract.portfolio.common.domain.PeriodFrequencyType;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransactionRepository;
import org.apache.fineract.portfolio.loanaccount.domain.LoanAccountService;
import org.apache.fineract.portfolio.loanaccount.serialization.LoanChargeValidator;
import org.apache.fineract.portfolio.loanaccount.service.LoanChargeService;
import org.apache.fineract.portfolio.accountdetails.domain.AccountType;

/**
 * The write side of the loan API, in memory.
 *
 * Fineract's write services ({@code LoanWritePlatformServiceJpaRepositoryImpl}, {@code LoanAccountDomainServiceJpa},
 * {@code LoanAdjustmentServiceImpl}, {@code LoanAssemblerImpl}, {@code LoanScheduleAssembler} and
 * {@code LoanApplicationWritePlatformServiceJpaRepositoryImpl}) live in fineract-provider and need a server, a database and
 * accounting. This class ports the steps of each operation that change a progressive loan's schedule and transactions,
 * in Fineract's order, and calls the same domain services. Each method names the Fineract method it ports.
 *
 * Left out on purpose: permissions, validation of the request JSON, notes, payment details, account transfers, standing
 * instructions, delinquency tagging, business events, journal entries and accrual processing. Re-age and
 * re-amortisation go through Fineract's own {@link LoanReAgingService} and {@link LoanReAmortizationService}.
 *
 * Each operation ends as a Fineract request ends: the loan and its new entities are saved.
 */
public final class InMemoryLoanWritePlatformService {

    public static final String DATE_FORMAT = "dd MMMM yyyy";
    private static final DateTimeFormatter FORMAT = DateTimeFormatter.ofPattern(DATE_FORMAT, Locale.ENGLISH);

    private final InMemoryStore store;
    private final FromJsonHelper fromJsonHelper = new FromJsonHelper();
    private final InMemoryLoanAssembler loanAssembler;
    private final LoanUtilService loanUtilService;
    private final LoanScheduleService loanScheduleService;
    private final LoanScheduleComponent loanScheduleComponent;
    private final LoanDisbursementService loanDisbursementService;
    private final LoanDownPaymentHandlerService loanDownPaymentHandlerService;
    private final LoanRefundService loanRefundService;
    private final ReprocessLoanTransactionsService reprocessLoanTransactionsService;
    private final LoanTransactionProcessingService loanTransactionProcessingService;
    private final LoanLifecycleStateMachine loanLifecycleStateMachine;
    private final LoanBalanceService loanBalanceService;
    private final LoanChargeValidator loanChargeValidator;
    private final LoanChargeService loanChargeService;
    private final LoanRepaymentScheduleTransactionProcessorFactory processorFactory;
    private final LoanReAgingService loanReAgingService;
    private final LoanReAmortizationService loanReAmortizationService;
    private final LoanAccountService loanAccountService;
    private final LoanTransactionRepository loanTransactionRepository;

    InMemoryLoanWritePlatformService(final InMemoryStore store, final InMemoryLoanAssembler loanAssembler,
            final LoanUtilService loanUtilService, final LoanScheduleService loanScheduleService,
            final LoanScheduleComponent loanScheduleComponent, final LoanDisbursementService loanDisbursementService,
            final LoanDownPaymentHandlerService loanDownPaymentHandlerService, final LoanRefundService loanRefundService,
            final ReprocessLoanTransactionsService reprocessLoanTransactionsService,
            final LoanTransactionProcessingService loanTransactionProcessingService,
            final LoanLifecycleStateMachine loanLifecycleStateMachine, final LoanBalanceService loanBalanceService,
            final LoanChargeValidator loanChargeValidator, final LoanChargeService loanChargeService,
            final LoanRepaymentScheduleTransactionProcessorFactory processorFactory, final LoanReAgingService loanReAgingService,
            final LoanReAmortizationService loanReAmortizationService, final LoanAccountService loanAccountService,
            final LoanTransactionRepository loanTransactionRepository) {
        this.store = store;
        this.loanAssembler = loanAssembler;
        this.loanUtilService = loanUtilService;
        this.loanScheduleService = loanScheduleService;
        this.loanScheduleComponent = loanScheduleComponent;
        this.loanDisbursementService = loanDisbursementService;
        this.loanDownPaymentHandlerService = loanDownPaymentHandlerService;
        this.loanRefundService = loanRefundService;
        this.reprocessLoanTransactionsService = reprocessLoanTransactionsService;
        this.loanTransactionProcessingService = loanTransactionProcessingService;
        this.loanLifecycleStateMachine = loanLifecycleStateMachine;
        this.loanBalanceService = loanBalanceService;
        this.loanChargeValidator = loanChargeValidator;
        this.loanChargeService = loanChargeService;
        this.processorFactory = processorFactory;
        this.loanReAgingService = loanReAgingService;
        this.loanReAmortizationService = loanReAmortizationService;
        this.loanAccountService = loanAccountService;
        this.loanTransactionRepository = loanTransactionRepository;
    }

    public static String format(final LocalDate date) {
        return date.format(FORMAT);
    }

    /** Builds the {@link JsonCommand} the loan API would build for this request body. */
    public JsonCommand command(final Long loanId, final String json) {
        return JsonCommand.from(json, fromJsonHelper.parse(json), fromJsonHelper, "LOAN", loanId, null, null, null, loanId, null, null,
                null, null, null, null, null, null);
    }

    public Loan loan(final Long loanId) {
        return loanAssembler.assembleFrom(loanId);
    }

    // ------------------------------------------------------------------ create and approve

    /**
     * Ports {@code LoanAssemblerImpl.assembleFrom(JsonCommand)} with {@code LoanScheduleAssembler.assembleLoanTerms} and
     * {@code assembleLoanProductRelatedDetail}, for an individual loan on a product whose attributes may be overridden.
     */
    public Loan createLoan(final LoanProduct product, final LoanApplication application) {
        final LoanProductRelatedDetail productDetail = product.getLoanProductRelatedDetail();
        final Integer numberOfRepayments = valueOr(application.numberOfRepayments, productDetail.getNumberOfRepayments());
        final Integer repaymentEvery = valueOr(application.repaymentEvery, productDetail.getRepayEvery());
        final PeriodFrequencyType repaymentFrequencyType = valueOr(application.repaymentFrequencyType,
                productDetail.getRepaymentPeriodFrequencyType());
        final BigDecimal interestRatePerPeriod = valueOr(application.interestRatePerPeriod, productDetail.getNominalInterestRatePerPeriod());
        final PeriodFrequencyType interestRateFrequencyType = productDetail.getInterestPeriodFrequencyType();
        final BigDecimal annualRate = new AprCalculator().calculateFrom(interestRateFrequencyType, interestRatePerPeriod,
                numberOfRepayments, repaymentEvery, repaymentFrequencyType, product.fetchDaysInYearType());
        final BigDecimal principal = valueOr(application.principal, productDetail.getPrincipal().getAmount());

        final LoanProductRelatedDetail detail = new LoanProductRelatedDetail(product.getCurrency(), principal, interestRatePerPeriod,
                interestRateFrequencyType, annualRate, valueOr(application.interestType, productDetail.getInterestMethod()),
                valueOr(application.interestCalculationPeriodType, productDetail.getInterestCalculationPeriodMethod()),
                productDetail.isAllowPartialPeriodInterestCalculation(), repaymentEvery, repaymentFrequencyType, numberOfRepayments,
                application.graceOnPrincipalPayment, productDetail.getRecurringMoratoriumOnPrincipalPeriods(),
                application.graceOnInterestPayment, application.graceOnInterestCharged,
                valueOr(application.amortizationType, productDetail.getAmortizationMethod()), productDetail.getInArrearsTolerance()
                        == null ? null : productDetail.getInArrearsTolerance().getAmount(),
                productDetail.getGraceOnArrearsAgeing(), productDetail.getDaysInMonthType(), productDetail.getDaysInYearType(),
                productDetail.isInterestRecalculationEnabled(), productDetail.isEqualAmortization(), productDetail.isEnableDownPayment(),
                productDetail.getDisbursedAmountPercentageForDownPayment(), productDetail.isEnableAutoRepaymentForDownPayment(),
                productDetail.getLoanScheduleType(), productDetail.getLoanScheduleProcessingType(), productDetail.getFixedLength(),
                productDetail.isEnableAccrualActivityPosting(), productDetail.getSupportedInterestRefundTypes(),
                productDetail.getChargeOffBehaviour(), productDetail.isInterestRecognitionOnDisbursementDate(),
                productDetail.getDaysInYearCustomStrategy(), false, null, null, null,
                valueOr(application.installmentAmountInMultiplesOf, productDetail.getInstallmentAmountInMultiplesOf()), false, null,
                null, null, false);

        final LocalDate expectedDisbursementDate = valueOr(application.expectedDisbursementDate, application.submittedOnDate);
        // Loan's constructor reads only the term, the dates and (for the down payment) the currency from these terms.
        final LoanApplicationTerms terms = new LoanApplicationTerms.Builder().currency(product.getCurrency().toData())
                .loanTermFrequency(valueOr(application.loanTermFrequency, numberOfRepayments * repaymentEvery))
                .loanTermPeriodFrequencyType(valueOr(application.loanTermFrequencyType, repaymentFrequencyType))
                .expectedDisbursementDate(expectedDisbursementDate).repaymentsStartingFromDate(application.repaymentsStartingFromDate)
                .build();

        final Loan loan = Loan.newIndividualLoanApplication(null, InMemoryParties.client(store), AccountType.INDIVIDUAL, product,
                null, null, null, processorFactory.determineProcessor(product.getTransactionProcessingStrategyCode()), detail,
                new HashSet<>(), null, application.fixedEmiAmount, new ArrayList<>(), application.maxOutstandingLoanBalance, false, false, null, new ArrayList<>(), null,
                ExternalId.empty(), terms, product.isEnableInstallmentLevelDelinquency(), application.submittedOnDate,
                product.isAllowFullTermForTranche());

        copyAdvancedPaymentRulesIfApplicable(product.getTransactionProcessingStrategyCode(), product, loan);
        store.saveLoan(loan);
        loanScheduleService.regenerateRepaymentSchedule(loan, loanUtilService.buildScheduleGeneratorDTO(loan, null));
        return store.saveLoan(loan);
    }

    /** As {@code LoanAssemblerImpl.copyAdvancedPaymentRulesIfApplicable}. */
    private void copyAdvancedPaymentRulesIfApplicable(final String transactionProcessingStrategyCode, final LoanProduct loanProduct,
            final Loan loanApplication) {
        if (transactionProcessingStrategyCode.equals(AdvancedPaymentScheduleTransactionProcessor.ADVANCED_PAYMENT_ALLOCATION_STRATEGY)) {
            final List<LoanPaymentAllocationRule> loanPaymentAllocationRules = loanProduct.getPaymentAllocationRules().stream()
                    .map(r -> new LoanPaymentAllocationRule(loanApplication, r.getTransactionType(), r.getAllocationTypes(),
                            r.getFutureInstallmentAllocationRule()))
                    .toList();
            final List<LoanPaymentAllocationRule> paymentAllocationRules = loanApplication.getPaymentAllocationRules();
            paymentAllocationRules.clear();
            paymentAllocationRules.addAll(loanPaymentAllocationRules);

            if (loanProduct.getCreditAllocationRules() != null && !loanProduct.getCreditAllocationRules().isEmpty()) {
                final List<LoanCreditAllocationRule> loanCreditAllocationRules = loanProduct.getCreditAllocationRules().stream()
                        .map(r -> new LoanCreditAllocationRule(loanApplication, r.getTransactionType(), r.getAllocationTypes())).toList();
                final List<LoanCreditAllocationRule> creditAllocationRules = loanApplication.getCreditAllocationRules();
                creditAllocationRules.clear();
                creditAllocationRules.addAll(loanCreditAllocationRules);
            }
        }
    }

    /** Ports {@code LoanScheduleAssembler.assembleLoanApproval}. */
    public Loan approve(final Long loanId, final LocalDate approvedOn, final BigDecimal approvedAmount,
            final LocalDate expectedDisbursementDate) {
        final Loan loan = loan(loanId);
        loanLifecycleStateMachine.transition(LoanEvent.LOAN_APPROVED, loan);
        if (approvedAmount != null) {
            loan.setApprovedPrincipal(approvedAmount);
            loan.getLoanRepaymentScheduleDetail().setPrincipal(approvedAmount);
        }
        loan.setApprovedOnDate(approvedOn);
        if (expectedDisbursementDate != null) {
            loan.setExpectedDisbursementDate(expectedDisbursementDate);
        }
        loanScheduleService.regenerateRepaymentSchedule(loan, loanUtilService.buildScheduleGeneratorDTO(loan, null));
        return store.saveLoan(loan);
    }

    // ------------------------------------------------------------------ disbursement

    /** Ports {@code LoanWritePlatformServiceJpaRepositoryImpl.disburseLoan} for a disbursement to cash. */
    public LoanTransaction disburse(final Long loanId, final LocalDate actualDisbursementDate, final BigDecimal amount) {
        final JsonCommand command = command(loanId, "{\"actualDisbursementDate\":\"" + format(actualDisbursementDate) + "\""
                + (amount == null ? "" : ",\"transactionAmount\":" + amount.toPlainString()) + ",\"dateFormat\":\"" + DATE_FORMAT
                + "\",\"locale\":\"en\"}");
        final Loan loan = loan(loanId);

        if (loan.loanProduct().isDisallowExpectedDisbursements()) {
            final List<LoanDisbursementDetails> filteredList = loan.getDisbursementDetails().stream()
                    .filter(disbursementDetails -> disbursementDetails.actualDisbursementDate() == null).toList();
            if (filteredList.isEmpty()) {
                final LocalDate artificialExpectedDate = loan.getExpectedDisbursedOnLocalDate();
                final LoanDisbursementDetails disbursementDetail = new LoanDisbursementDetails(artificialExpectedDate, null,
                        loan.getDisbursedAmount(), null, false);
                disbursementDetail.updateLoan(loan);
                loan.getAllDisbursementDetails().add(disbursementDetail);
            }
        }

        final LocalDate nextPossibleRepaymentDate = loan.getNextPossibleRepaymentDateForRescheduling();
        if (!loan.isMultiDisburmentLoan()) {
            loan.setActualDisbursementDate(actualDisbursementDate);
        }
        final ScheduleGeneratorDTO scheduleGeneratorDTO = loanUtilService.buildScheduleGeneratorDTO(loan, null);
        final Money amountBeforeAdjust = loan.getPrincipal();
        LoanTransaction disbursementTransaction = null;

        if (canDisburse(loan)) {
            final Money disburseAmount = loanDisbursementService.adjustDisburseAmount(loan, command, actualDisbursementDate);
            final Money amountToDisburse = disburseAmount.copy();
            boolean recalculateSchedule = amountBeforeAdjust.isNotEqualTo(loan.getPrincipal());

            disbursementTransaction = LoanTransaction.disbursement(loan, amountToDisburse, null, actualDisbursementDate,
                    ExternalId.empty(), loan.getTotalOverpaidAsMoney());
            disbursementTransaction.updateLoan(loan);
            loan.addLoanTransaction(disbursementTransaction);
            loanTransactionRepository.saveAndFlush(disbursementTransaction);

            if (loan.getRepaymentScheduleInstallments().isEmpty()) {
                recalculateSchedule = true;
            }
            // regenerateScheduleOnDisbursement, for a progressive loan without an EMI change or a rescheduled date
            if (loan.isActualDisbursedOnDateEarlierOrLaterThanExpected(actualDisbursementDate) || recalculateSchedule) {
                if (loan.isProgressiveSchedule()) {
                    loanScheduleService.regenerateRepaymentSchedule(loan, scheduleGeneratorDTO);
                }
            }
            // disburseLoan (private)
            loan.updateLoanScheduleDependentDerivedFields();
            loanScheduleService.regenerateRepaymentSchedule(loan, scheduleGeneratorDTO);
            loan.updateSummaryWithTotalFeeChargesDueAtDisbursement(loan.deriveSumTotalOfChargesDueAtDisbursement());
            loan.updateLoanRepaymentPeriodsDerivedFields(actualDisbursementDate);
            loanDisbursementService.handleDisbursementTransaction(loan, actualDisbursementDate, null);
            loanBalanceService.updateLoanSummaryDerivedFields(loan);
            if (loan.getLoanProduct().isMultiDisburseLoan() || loan.isProgressiveSchedule()) {
                final List<LoanTransaction> allNonContraTransactionsPostDisbursement = loanTransactionRepository
                        .findNonReversedTransactionsForReprocessingByLoan(loan);
                if (!allNonContraTransactionsPostDisbursement.isEmpty()) {
                    reprocessLoanTransactionsService.reprocessTransactions(loan);
                }
                loanBalanceService.updateLoanSummaryDerivedFields(loan);
            }
            loanLifecycleStateMachine.transition(LoanEvent.LOAN_DISBURSED, loan);
            loan.adjustNetDisbursalAmount(amountToDisburse.getAmount());

            if (loan.isAutoRepaymentForDownPaymentEnabled()) {
                loanDownPaymentHandlerService.handleDownPayment(scheduleGeneratorDTO, command, disbursementTransaction, loan);
            }
        }
        loan.updateLoanScheduleDependentDerivedFields();
        store.saveLoan(loan);
        return disbursementTransaction;
    }

    /** As {@code LoanWritePlatformServiceJpaRepositoryImpl.canDisburse}. */
    private boolean canDisburse(final Loan loan) {
        final LoanStatus statusEnum = loanLifecycleStateMachine.dryTransition(LoanEvent.LOAN_DISBURSED, loan);
        boolean isMultiTrancheDisburse = false;
        final LoanStatus actualLoanStatus = loan.getStatus();
        if ((actualLoanStatus.isActive() || actualLoanStatus.isClosedObligationsMet() || actualLoanStatus.isOverpaid())
                && loan.isAllTranchesNotDisbursed()) {
            isMultiTrancheDisburse = true;
        }
        return !statusEnum.hasStateOf(actualLoanStatus) || isMultiTrancheDisburse;
    }

    // ------------------------------------------------------------------ repayments

    /**
     * Ports {@code LoanAccountDomainServiceJpa.makeRepayment} for a repayment-like transaction: a repayment, a down
     * payment, a goodwill credit, a merchant-issued refund, a payout refund or an interest payment waiver.
     */
    public LoanTransaction makeRepayment(final Long loanId, final LoanTransactionType repaymentTransactionType,
            final LocalDate transactionDate, final BigDecimal transactionAmount) {
        final Loan loan = loan(loanId);
        loanUtilService.checkClientOrGroupActive(loan);
        final Money repaymentAmount = Money.of(loan.getCurrency(), transactionAmount);
        final LoanTransaction newRepaymentTransaction = LoanTransaction.repaymentType(repaymentTransactionType, loan.getOffice(),
                repaymentAmount, null, transactionDate, ExternalId.empty(), null);

        LocalDate recalculateFrom = null;
        if (loan.isInterestBearingAndInterestRecalculationEnabled()) {
            recalculateFrom = transactionDate;
        }
        final ScheduleGeneratorDTO scheduleGeneratorDTO = loanUtilService.buildScheduleGeneratorDTO(loan, recalculateFrom,
                transactionDate, null);

        loanChargeValidator.validateRepaymentTypeTransactionNotBeforeAChargeRefund(loan, newRepaymentTransaction, "created");
        loanDownPaymentHandlerService.handleRepaymentOrRecoveryOrWaiverTransaction(loan, newRepaymentTransaction, null,
                scheduleGeneratorDTO);

        loanAccountService.saveLoanTransactionWithDataIntegrityViolationChecks(newRepaymentTransaction);
        store.saveLoan(loan);
        return newRepaymentTransaction;
    }

    /**
     * Ports {@code LoanAdjustmentServiceImpl.adjustLoanTransaction} for an undo: the transaction is reversed and no new
     * transaction takes its place.
     */
    public void undoTransaction(final Long loanId, final Long transactionId) {
        final Loan loan = loan(loanId);
        final LoanTransaction transactionToAdjust = loanTransactionRepository.findByIdAndLoanId(transactionId, loanId)
                .orElseThrow(() -> new IllegalArgumentException("No transaction " + transactionId + " on loan " + loanId));
        if (transactionToAdjust.hasChargebackLoanTransactionRelations()) {
            throw new GeneralPlatformDomainRuleException("error.msg.loan.transaction.update.not.allowed",
                    "Loan transaction: " + transactionId + " update not allowed as loan transaction is linked to other transactions",
                    transactionId);
        }
        final LocalDate transactionDate = transactionToAdjust.getTransactionDate();
        final LoanTransaction newTransactionDetail = LoanTransaction.repaymentType(transactionToAdjust.getTypeOf(), loan.getOffice(),
                Money.zero(loan.getCurrency()), null, transactionDate, ExternalId.empty(), transactionToAdjust.getChargeRefundChargeType());

        LocalDate recalculateFrom = null;
        if (loan.isInterestBearingAndInterestRecalculationEnabled()) {
            recalculateFrom = transactionToAdjust.getTransactionDate();
        }
        final ScheduleGeneratorDTO scheduleGeneratorDTO = loanUtilService.buildScheduleGeneratorDTO(loan, recalculateFrom);

        // adjustExistingTransaction
        loanChargeValidator.validateRepaymentTypeTransactionNotBeforeAChargeRefund(transactionToAdjust.getLoan(), transactionToAdjust,
                "reversed");
        transactionToAdjust.reverse(ExternalId.empty());
        transactionToAdjust.manuallyAdjustedOrReversed();
        if (transactionToAdjust.getTypeOf().equals(LoanTransactionType.MERCHANT_ISSUED_REFUND)
                || transactionToAdjust.getTypeOf().equals(LoanTransactionType.PAYOUT_REFUND)) {
            loan.getLoanTransactions().stream().filter(LoanTransaction::isNotReversed)
                    .filter(loanTransaction -> loanTransaction.getLoanTransactionRelations().stream()
                            .anyMatch(relation -> relation.getRelationType().equals(LoanTransactionRelationTypeEnum.RELATED)
                                    && relation.getToTransaction().getId().equals(transactionToAdjust.getId())))
                    .forEach(loanTransaction -> {
                        loanTransaction.reverse();
                        loanTransaction.manuallyAdjustedOrReversed();
                    });
        }
        if (newTransactionDetail.isRepaymentLikeType() || newTransactionDetail.isWaiver()) {
            loanDownPaymentHandlerService.handleRepaymentOrRecoveryOrWaiverTransaction(loan, newTransactionDetail, transactionToAdjust,
                    scheduleGeneratorDTO);
        } else if (transactionToAdjust.isCreditBalanceRefund() || transactionToAdjust.isChargeback()) {
            // A reversed credit balance refund or chargeback is not repayment-like: Fineract replays the loan
            // through its regular reprocessing when the next change happens. Do it now.
            if (loan.isProgressiveSchedule()) {
                loanScheduleService.regenerateRepaymentSchedule(loan, scheduleGeneratorDTO);
            }
            reprocessLoanTransactionsService.reprocessTransactions(loan);
        }
        loanLifecycleStateMachine.determineAndTransition(loan, loan.getLastUserTransactionDate());
        store.saveLoan(loan);
    }

    // ------------------------------------------------------------------ chargeback and refunds

    /** Ports {@code LoanWritePlatformServiceJpaRepositoryImpl.chargebackLoanTransaction} and {@code handleChargebackTransaction}. */
    public LoanTransaction chargeback(final Long loanId, final Long transactionId, final BigDecimal transactionAmount) {
        final LoanTransaction loanTransaction = loanTransactionRepository.findByIdAndLoanId(transactionId, loanId)
                .orElseThrow(() -> new IllegalArgumentException("No transaction " + transactionId + " on loan " + loanId));
        if (loanTransaction.isReversed() || !loanTransaction.isTypeAllowedForChargeback()) {
            throw new GeneralPlatformDomainRuleException("error.msg.loan.chargeback.operation.not.allowed",
                    "Loan transaction:" + transactionId + " chargeback not allowed", transactionId);
        }
        final Loan loan = loan(loanId);
        final LocalDate transactionDate = DateUtils.getBusinessLocalDate();
        final Money transactionAmountAsMoney = Money.of(loan.getCurrency(), transactionAmount);
        final LoanTransaction newTransaction = LoanTransaction.chargeback(loan, transactionAmountAsMoney, null, transactionDate,
                ExternalId.empty());

        if (loan.isInterestBearing() && loan.isInterestRecalculationEnabled() && loan.isProgressiveSchedule()) {
            final ScheduleGeneratorDTO scheduleGeneratorDTO = loanUtilService.buildScheduleGeneratorDTO(loan, null);
            loanScheduleService.regenerateRepaymentSchedule(loan, scheduleGeneratorDTO);
        }
        final LoanTransactionRelation loanTransactionRelation = LoanTransactionRelation.linkToTransaction(loanTransaction, newTransaction,
                LoanTransactionRelationTypeEnum.CHARGEBACK);
        store.persist(loanTransactionRelation);

        // handleChargebackTransaction
        if (loan.isInterestBearing() && loan.isInterestRecalculationEnabled()) {
            loan.addLoanTransaction(newTransaction);
            reprocessLoanTransactionsService.reprocessTransactions(loan);
        } else {
            loan.addLoanTransaction(newTransaction);
            loanTransactionProcessingService.processLatestTransaction(loan.getTransactionProcessingStrategyCode(), newTransaction,
                    new TransactionCtx(loan.getCurrency(), loan.getRepaymentScheduleInstallments(), loan.getActiveCharges(),
                            new MoneyHolder(loan.getTotalOverpaidAsMoney()), null, loan.getActiveLoanTermVariations()));
        }
        loanLifecycleStateMachine.determineAndTransition(loan, newTransaction.getTransactionDate());

        loanTransactionRepository.saveAndFlush(newTransaction);
        store.saveLoan(loan);
        return newTransaction;
    }

    /** Ports {@code LoanAccountDomainServiceJpa.creditBalanceRefund}. */
    public LoanTransaction creditBalanceRefund(final Long loanId, final LocalDate transactionDate, final BigDecimal transactionAmount) {
        final Loan loan = loan(loanId);
        if (transactionDate.isAfter(DateUtils.getBusinessLocalDate())) {
            throw new GeneralPlatformDomainRuleException("error.msg.transaction.date.cannot.be.in.the.future",
                    "Loan: " + loan.getId() + ", Credit Balance Refund transaction cannot be created for the future.", loan.getId());
        }
        if (loan.isChargedOff() && DateUtils.isBefore(transactionDate, loan.getChargedOffOnDate())) {
            throw new GeneralPlatformDomainRuleException("error.msg.transaction.date.cannot.be.earlier.than.charge.off.date",
                    "Loan: " + loan.getId() + " backdated transaction is not allowed.", loan.getId());
        }
        final Money refundAmount = Money.of(loan.getCurrency(), transactionAmount);
        final LoanTransaction newCreditBalanceRefundTransaction = LoanTransaction.creditBalanceRefund(loan, loan.getOffice(), refundAmount,
                transactionDate, ExternalId.empty(), null);
        loanRefundService.creditBalanceRefund(loan, newCreditBalanceRefundTransaction);
        loanTransactionRepository.saveAndFlush(newCreditBalanceRefundTransaction);
        store.saveLoan(loan);
        return newCreditBalanceRefundTransaction;
    }

    // ------------------------------------------------------------------ charge-off

    /** Ports {@code LoanWritePlatformServiceJpaRepositoryImpl.chargeOff}. */
    public LoanTransaction chargeOff(final Long loanId, final LocalDate transactionDate) {
        final Loan loan = loan(loanId);
        if (!loan.isOpen()) {
            throw new GeneralPlatformDomainRuleException("error.msg.loan.is.not.active",
                    "Loan: " + loanId + " Charge-off is not allowed. Loan Account is not Active", loanId);
        }
        if (loan.isChargedOff()) {
            throw new GeneralPlatformDomainRuleException("error.msg.loan.is.already.charged.off", "Loan: " + loanId + " is already charged-off",
                    loanId);
        }
        if (DateUtils.isBefore(transactionDate, loan.getLastUserTransactionDate())) {
            throw new GeneralPlatformDomainRuleException("error.msg.loan.charge.off.is.before.than.the.last.user.transaction",
                    "Loan: " + loanId + " charge-off cannot be executed. User transaction was found after the charge-off transaction date!",
                    loanId);
        }
        if (loan.hasMonetaryActivityAfter(transactionDate)) {
            throw new GeneralPlatformDomainRuleException("error.msg.loan.monetary.transactions.after.charge.off",
                    "Loan: " + loanId + " charge-off cannot be executed. Loan has monetary activity after the charge-off transaction date!",
                    loanId);
        }
        loan.markAsChargedOff(transactionDate, null, null);
        loan.getLoanTransactions().stream().filter(lt -> lt.isAccrual() || lt.isAccrualAdjustment())
                .filter(transaction -> loan.getLoanProductRelatedDetail().isInterestRecognitionOnDisbursementDate()
                        ? !DateUtils.isBefore(transaction.getTransactionDate(), transactionDate)
                        : DateUtils.isAfter(transaction.getTransactionDate(), transactionDate))
                .forEach(LoanTransaction::reverse);

        final LoanTransaction chargeOffTransaction;
        if (loan.isInterestBearingAndInterestRecalculationEnabled()) {
            final ScheduleGeneratorDTO scheduleGeneratorDTO = loanUtilService.buildScheduleGeneratorDTO(loan, null, null);
            loanScheduleService.regenerateRepaymentScheduleWithInterestRecalculation(loan, scheduleGeneratorDTO);
            chargeOffTransaction = LoanTransaction.chargeOff(loan, transactionDate, ExternalId.empty());
            reprocessLoanTransactionsService.reprocessTransactions(loan, List.of(chargeOffTransaction));
            loan.addLoanTransaction(chargeOffTransaction);
        } else {
            chargeOffTransaction = LoanTransaction.chargeOff(loan, transactionDate, ExternalId.empty());
            reprocessLoanTransactionsService.processLatestTransaction(chargeOffTransaction, loan);
            loan.addLoanTransaction(chargeOffTransaction);
        }
        loanTransactionRepository.saveAndFlush(chargeOffTransaction);
        store.saveLoan(loan);
        return chargeOffTransaction;
    }

    // ------------------------------------------------------------------ close of business

    /**
     * Ports the close-of-business step {@code LoanInterestRecalculationCOBBusinessStep} with
     * {@code LoanWritePlatformServiceJpaRepositoryImpl.recalculateInterest} for a progressive loan. The other COB steps
     * (accruals, delinquency, charges on overdue loans) are outside the slice.
     */
    public void runInterestRecalculationStep(final Long loanId) {
        final Loan loan = loan(loanId);
        final boolean hasOverdueInstallment = loan.getRepaymentScheduleInstallments().stream()
                .anyMatch(installment -> DateUtils.isBeforeBusinessDate(installment.getDueDate()) && !installment.isObligationsMet());
        if (!loan.getStatus().isActive() || loan.isNpa() || loan.isChargedOff() || !loan.isInterestBearingAndInterestRecalculationEnabled()
                || loan.getLoanInterestRecalculationDetails().disallowInterestCalculationOnPastDue() || !hasOverdueInstallment) {
            return;
        }
        loanScheduleService.recalculateScheduleFromLastTransaction(loan, null, new ArrayList<>(), new ArrayList<>(), true);
        loanBalanceService.updateLoanSummaryDerivedFields(loan);
        store.saveLoan(loan);
    }

    // ------------------------------------------------------------------ re-age and re-amortisation

    /** Calls Fineract's {@link LoanReAgingService#reAge} with the request body the API would pass. */
    public LoanTransaction reAge(final Long loanId, final int frequencyNumber, final PeriodFrequencyType frequencyType,
            final LocalDate startDate, final int numberOfInstallments, final String reAgeInterestHandling) {
        final StringBuilder json = new StringBuilder("{\"frequencyNumber\":").append(frequencyNumber).append(",\"frequencyType\":\"")
                .append(frequencyType.name()).append("\",\"startDate\":\"").append(format(startDate)).append("\",\"numberOfInstallments\":")
                .append(numberOfInstallments);
        if (reAgeInterestHandling != null) {
            json.append(",\"reAgeInterestHandling\":\"").append(reAgeInterestHandling).append('"');
        }
        json.append(",\"dateFormat\":\"").append(DATE_FORMAT).append("\",\"locale\":\"en\"}");
        final Long transactionId = loanReAgingService.reAge(loanId, command(loanId, json.toString())).getResourceId();
        final Loan loan = loan(loanId);
        store.saveLoan(loan);
        return latest(loan, LoanTransactionType.REAGE);
    }

    /** Calls Fineract's {@link LoanReAgingService#undoReAge}. */
    public void undoReAge(final Long loanId) {
        loanReAgingService.undoReAge(loanId, command(loanId, "{\"dateFormat\":\"" + DATE_FORMAT + "\",\"locale\":\"en\"}"));
        store.saveLoan(loan(loanId));
    }

    /** Calls Fineract's {@link LoanReAmortizationService#reAmortize}. */
    public LoanTransaction reAmortize(final Long loanId, final String reAmortizationInterestHandling) {
        final String json = "{" + (reAmortizationInterestHandling == null ? ""
                : "\"reAmortizationInterestHandling\":\"" + reAmortizationInterestHandling + "\",") + "\"dateFormat\":\"" + DATE_FORMAT
                + "\",\"locale\":\"en\"}";
        loanReAmortizationService.reAmortize(loanId, command(loanId, json));
        final Loan loan = loan(loanId);
        store.saveLoan(loan);
        return latest(loan, LoanTransactionType.REAMORTIZE);
    }

    /** Calls Fineract's {@link LoanReAmortizationService#undoReAmortize}. */
    public void undoReAmortize(final Long loanId) {
        loanReAmortizationService.undoReAmortize(loanId, command(loanId, "{\"dateFormat\":\"" + DATE_FORMAT + "\",\"locale\":\"en\"}"));
        store.saveLoan(loan(loanId));
    }

    private static LoanTransaction latest(final Loan loan, final LoanTransactionType type) {
        return loan.getLoanTransactions().stream().filter(t -> t.getTypeOf() == type).filter(LoanTransaction::isNotReversed)
                .max(Comparator.comparing(LoanTransaction::getTransactionDate).thenComparing(LoanTransaction::getId,
                        Comparator.nullsFirst(Comparator.naturalOrder())))
                .orElse(null);
    }

    private static <T> T valueOr(final T value, final T fallback) {
        return value != null ? value : fallback;
    }

    /** The transactions of a loan in the order the loan's Transactions tab shows them. */
    public static List<LoanTransaction> transactionsInDisplayOrder(final Loan loan) {
        return loan.getLoanTransactions().stream()
                .sorted(Comparator.comparing(LoanTransaction::getTransactionDate)
                        .thenComparing(t -> t.getCreatedDate().orElse(null), Comparator.nullsLast(Comparator.naturalOrder()))
                        .thenComparing(LoanTransaction::getId, Comparator.nullsLast(Comparator.naturalOrder())))
                .collect(Collectors.toList());
    }

}

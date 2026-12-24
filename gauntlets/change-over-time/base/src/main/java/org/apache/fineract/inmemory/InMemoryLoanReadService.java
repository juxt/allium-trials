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
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.stream.Collectors;
import org.apache.fineract.organisation.monetary.data.CurrencyData;
import org.apache.fineract.portfolio.loanaccount.data.DisbursementData;
import org.apache.fineract.portfolio.loanaccount.data.RepaymentScheduleRelatedLoanData;
import org.apache.fineract.portfolio.loanaccount.domain.Loan;
import org.apache.fineract.portfolio.loanaccount.domain.LoanDisbursementDetails;
import org.apache.fineract.portfolio.loanaccount.domain.LoanRepaymentScheduleInstallment;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransaction;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransactionType;
import org.apache.fineract.portfolio.loanaccount.loanschedule.data.LoanScheduleData;
import org.apache.fineract.portfolio.loanaccount.data.OutstandingAmountsDTO;
import org.apache.fineract.portfolio.loanaccount.data.ScheduleGeneratorDTO;
import org.apache.fineract.portfolio.loanaccount.service.LoanRepaymentScheduleService;
import org.apache.fineract.portfolio.loanaccount.service.LoanTransactionProcessingService;
import org.apache.fineract.portfolio.loanaccount.service.LoanUtilService;
import org.apache.fineract.portfolio.loanproduct.service.LoanEnumerations;

/**
 * The read side of the loan API, in memory: the repayment schedule and the transactions of {@code GET /loans/{id}}.
 *
 * The schedule comes from Fineract's own {@link LoanRepaymentScheduleService#extractLoanScheduleData}, fed with what
 * {@code LoanReadPlatformServiceImpl} reads by SQL. Transactions are listed as {@code retrieveLoanTransactions} lists them:
 * not invalid or contra, not reversed unless reversed by hand, ordered by date, creation and id.
 */
public final class InMemoryLoanReadService {

    private final LoanRepaymentScheduleService loanRepaymentScheduleService = new LoanRepaymentScheduleService(null);
    private final LoanUtilService loanUtilService;
    private final LoanTransactionProcessingService loanTransactionProcessingService;

    public InMemoryLoanReadService(final LoanUtilService loanUtilService,
            final LoanTransactionProcessingService loanTransactionProcessingService) {
        this.loanUtilService = loanUtilService;
        this.loanTransactionProcessingService = loanTransactionProcessingService;
    }

    /**
     * The amount that pays the loan off on a date, as {@code LoanReadPlatformServiceImpl.retrieveLoanPrePaymentTemplate}
     * computes it (the slice has no instalment charges to adjust).
     */
    public BigDecimal payOffAmount(final Loan loan, final LocalDate onDate) {
        final ScheduleGeneratorDTO scheduleGeneratorDTO = loanUtilService.buildScheduleGeneratorDTO(loan, null);
        final OutstandingAmountsDTO outstandingAmounts = loanTransactionProcessingService.fetchPrepaymentDetail(scheduleGeneratorDTO,
                onDate, loan);
        return outstandingAmounts.getTotalOutstanding().getAmount();
    }

    public LoanScheduleData repaymentSchedule(final Loan loan) {
        final CurrencyData currency = new CurrencyData(loan.getCurrencyCode(), null, loan.getCurrency().getDigitsAfterDecimal(),
                loan.getCurrency().getInMultiplesOf(), null, null);
        final BigDecimal principal = loan.isDisbursed() || loan.getDisbursedAmount().signum() > 0 ? loan.getDisbursedAmount()
                : loan.getPrincipal().getAmount();
        final RepaymentScheduleRelatedLoanData related = new RepaymentScheduleRelatedLoanData(loan.getExpectedDisbursedOnLocalDate(),
                loan.getActualDisbursementDate(), currency, principal, loan.getInArrearsTolerance().getAmount(),
                loan.getSummary() == null ? BigDecimal.ZERO : loan.getSummary().getTotalFeeChargesDueAtDisbursement());
        final List<DisbursementData> disbursements = new ArrayList<>();
        for (final LoanDisbursementDetails details : loan.getDisbursementDetails()) {
            final DisbursementData data = new DisbursementData(details.getId(), loan.getId(), details.expectedDisbursementDate(),
                    details.actualDisbursementDate(), details.getPrincipal(), loan.getNetDisbursalAmount(), null, null, BigDecimal.ZERO);
            data.setDisburseChargeAmount(BigDecimal.ZERO); // no disbursement charges in the slice
            disbursements.add(data);
        }
        final List<LoanRepaymentScheduleInstallment> installments = loan.getRepaymentScheduleInstallments().stream()
                .sorted(Comparator.comparingInt(LoanRepaymentScheduleInstallment::getInstallmentNumber)).collect(Collectors.toList());
        return loanRepaymentScheduleService.extractLoanScheduleData(installments, related, disbursements, List.of(),
                loan.isInterestRecalculationEnabled(), loan.getLoanProductRelatedDetail().getLoanScheduleType());
    }

    /** The transactions the Transactions tab shows, in its order. */
    public List<LoanTransaction> transactions(final Loan loan) {
        return InMemoryLoanWritePlatformService.transactionsInDisplayOrder(loan).stream()
                .filter(t -> t.getTypeOf() != LoanTransactionType.INVALID && t.getTypeOf() != LoanTransactionType.CONTRA)
                .filter(t -> t.isNotReversed() || t.isManuallyAdjustedOrReversed()).collect(Collectors.toList());
    }

    /** The display name of a transaction type, as the API's {@code type.value} gives it. */
    public static String typeName(final LoanTransaction transaction) {
        return LoanEnumerations.transactionType(transaction.getTypeOf()).getValue();
    }
}

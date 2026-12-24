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
import org.apache.fineract.portfolio.common.domain.PeriodFrequencyType;
import org.apache.fineract.portfolio.loanproduct.domain.AmortizationMethod;
import org.apache.fineract.portfolio.loanproduct.domain.InterestCalculationPeriodMethod;
import org.apache.fineract.portfolio.loanproduct.domain.InterestMethod;

/**
 * A loan application: the fields of Fineract's create-loan request ({@code POST /loans}) that the slice uses. A null
 * field takes the product's value.
 */
public final class LoanApplication {

    public String product;
    public LocalDate submittedOnDate;
    public LocalDate expectedDisbursementDate;
    public BigDecimal principal;
    /** The interest rate per period, in the product's interest rate frequency (the end-to-end tables call it annual). */
    public BigDecimal interestRatePerPeriod;
    public InterestMethod interestType;
    public InterestCalculationPeriodMethod interestCalculationPeriodType;
    public AmortizationMethod amortizationType;
    public Integer loanTermFrequency;
    public PeriodFrequencyType loanTermFrequencyType;
    public Integer repaymentEvery;
    public PeriodFrequencyType repaymentFrequencyType;
    public Integer numberOfRepayments;
    public Integer graceOnPrincipalPayment;
    public Integer graceOnInterestPayment;
    public Integer graceOnInterestCharged;
    public BigDecimal fixedEmiAmount;
    public LocalDate repaymentsStartingFromDate;
    public Integer installmentAmountInMultiplesOf;
    public BigDecimal maxOutstandingLoanBalance;

    public static LoanApplication of(final String product, final LocalDate submittedOnDate, final String principal,
            final int numberOfRepayments, final int repaymentEvery, final PeriodFrequencyType frequency) {
        final LoanApplication application = new LoanApplication();
        application.product = product;
        application.submittedOnDate = submittedOnDate;
        application.expectedDisbursementDate = submittedOnDate;
        application.principal = new BigDecimal(principal);
        application.numberOfRepayments = numberOfRepayments;
        application.repaymentEvery = repaymentEvery;
        application.repaymentFrequencyType = frequency;
        application.loanTermFrequency = numberOfRepayments * repaymentEvery;
        application.loanTermFrequencyType = frequency;
        return application;
    }

    public LoanApplication interestRate(final String rate) {
        this.interestRatePerPeriod = new BigDecimal(rate);
        return this;
    }
}

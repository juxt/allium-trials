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
package org.apache.fineract.portfolio.loanaccount.serialization;

import java.math.BigDecimal;
import org.apache.fineract.portfolio.loanaccount.domain.Loan;
import org.apache.fineract.portfolio.loanproduct.domain.LoanProduct;

/**
 * CUT (in-memory slice): Fineract's LoanApplicationValidator (2,266 lines) validates loan application JSON. The slice
 * keeps only {@link #getOverAppliedMax(Loan)}, which disbursement uses, copied as it is.
 */
public class LoanApplicationValidator {

    public BigDecimal getOverAppliedMax(Loan loan) {
        LoanProduct loanProduct = loan.getLoanProduct();

        // Check if overapplied calculation type and number are properly configured
        if (loanProduct.getOverAppliedCalculationType() == null || loanProduct.getOverAppliedNumber() == null) {
            // If overapplied calculation is not configured, return proposed principal (original behavior)
            return loan.getProposedPrincipal();
        }

        // For loans with approved amount modifications, use proposed principal as base to allow
        // disbursement up to the originally requested amount regardless of the reduced approved amount
        boolean hasApprovedAmountModification = loan.getApprovedPrincipal() != null && loan.getProposedPrincipal() != null
                && loan.getApprovedPrincipal().compareTo(loan.getProposedPrincipal()) != 0;

        BigDecimal basePrincipal;
        if (hasApprovedAmountModification) {
            // Use proposed principal for loans with approved amount modifications
            basePrincipal = loan.getProposedPrincipal();
        } else {
            // Use approved principal for normal loans
            basePrincipal = loan.getApprovedPrincipal() != null ? loan.getApprovedPrincipal() : loan.getProposedPrincipal();
        }

        if ("percentage".equals(loanProduct.getOverAppliedCalculationType())) {
            BigDecimal overAppliedNumber = BigDecimal.valueOf(loanProduct.getOverAppliedNumber());
            BigDecimal totalPercentage = BigDecimal.valueOf(1).add(overAppliedNumber.divide(BigDecimal.valueOf(100)));
            return basePrincipal.multiply(totalPercentage);
        } else {
            return basePrincipal.add(BigDecimal.valueOf(loanProduct.getOverAppliedNumber()));
        }
    }
}

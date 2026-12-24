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

import java.util.Map;
import org.apache.fineract.infrastructure.codes.domain.CodeValue;
import org.apache.fineract.infrastructure.core.api.JsonCommand;
import org.apache.fineract.infrastructure.core.domain.ExternalId;
import org.apache.fineract.organisation.staff.domain.Staff;
import org.apache.fineract.portfolio.fund.domain.Fund;
import org.apache.fineract.portfolio.loanaccount.domain.Loan;
import org.apache.fineract.portfolio.loanaccount.exception.LoanNotFoundException;
import org.apache.fineract.portfolio.loanaccount.service.LoanAssembler;
import org.apache.fineract.useradministration.domain.AppUser;

/** Finds loans in the {@link InMemoryStore}. Loan creation is in {@link InMemoryLoanWritePlatformService}. */
public final class InMemoryLoanAssembler implements LoanAssembler {

    private final InMemoryStore store;

    public InMemoryLoanAssembler(final InMemoryStore store) {
        this.store = store;
    }

    @Override
    public Loan assembleFrom(final Long accountId) {
        return store.findLoan(accountId).orElseThrow(() -> new LoanNotFoundException(accountId));
    }

    @Override
    public Loan assembleFrom(final Long accountId, final boolean loadLazyCollections) {
        return assembleFrom(accountId);
    }

    @Override
    public Loan assembleFrom(final ExternalId externalId) {
        return store.loans().stream().filter(l -> externalId.equals(l.getExternalId())).findFirst()
                .orElseThrow(() -> new LoanNotFoundException(externalId));
    }

    @Override
    public Loan assembleFrom(final ExternalId externalId, final boolean loadLazyCollections) {
        return assembleFrom(externalId);
    }

    @Override
    public Loan assembleFrom(final JsonCommand command) {
        throw new UnsupportedOperationException("Create loans with InMemoryLoanWritePlatformService.createLoan");
    }

    @Override
    public void accountNumberGeneration(final JsonCommand command, final Loan loan) {}

    @Override
    public CodeValue findCodeValueByIdIfProvided(final Long codeValueId) {
        return null;
    }

    @Override
    public Fund findFundByIdIfProvided(final Long fundId) {
        return null;
    }

    @Override
    public Staff findLoanOfficerByIdIfProvided(final Long loanOfficerId) {
        return null;
    }

    @Override
    public Map<String, Object> updateFrom(final JsonCommand command, final Loan loan) {
        throw new UnsupportedOperationException("Loan modification is outside the slice");
    }

    @Override
    public Map<String, Object> updateLoanApplicationAttributesForWithdrawal(final Loan loan, final JsonCommand command,
            final AppUser currentUser) {
        throw new UnsupportedOperationException("Loan withdrawal is outside the slice");
    }

    @Override
    public Map<String, Object> updateLoanApplicationAttributesForRejection(final Loan loan, final JsonCommand command,
            final AppUser currentUser) {
        throw new UnsupportedOperationException("Loan rejection is outside the slice");
    }
}

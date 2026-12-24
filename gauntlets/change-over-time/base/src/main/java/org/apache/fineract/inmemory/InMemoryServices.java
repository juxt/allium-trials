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

import jakarta.persistence.FlushModeType;
import java.util.function.Supplier;
import org.apache.fineract.infrastructure.core.persistence.FlushModeHandler;
import org.apache.fineract.infrastructure.event.business.BusinessEventListener;
import org.apache.fineract.infrastructure.event.business.domain.BusinessEvent;
import org.apache.fineract.infrastructure.event.business.service.BusinessEventNotifierService;
import org.apache.fineract.organisation.monetary.domain.Money;
import org.apache.fineract.portfolio.loanaccount.domain.Loan;
import org.apache.fineract.portfolio.loanaccount.domain.LoanAccountService;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransaction;
import org.apache.fineract.portfolio.loanaccount.service.CapitalizedIncomeBalanceService;
import org.apache.fineract.portfolio.loanaccount.service.LoanJournalEntryPoster;

/**
 * Small in-memory stand-ins for Fineract's infrastructure services.
 */
public final class InMemoryServices {

    private InMemoryServices() {}

    /** Business events are external notifications. Nothing in the slice listens to them. */
    public static final class NoBusinessEvents implements BusinessEventNotifierService {

        @Override
        public void notifyPreBusinessEvent(final BusinessEvent<?> businessEvent) {}

        @Override
        public void notifyPostBusinessEvent(final BusinessEvent<?> businessEvent) {}

        @Override
        public <T extends BusinessEvent<?>> void addPreBusinessEventListener(final Class<T> eventType,
                final BusinessEventListener<T> listener) {}

        @Override
        public <T extends BusinessEvent<?>> void addPostBusinessEventListener(final Class<T> eventType,
                final BusinessEventListener<T> listener) {}

        @Override
        public void startExternalEventRecording() {}

        @Override
        public void stopExternalEventRecording() {}

        @Override
        public void resetEventRecording() {}
    }

    /** Accounting (journal entries) is outside the slice. */
    public static final class NoJournalEntries implements LoanJournalEntryPoster {

        @Override
        public void postJournalEntriesForLoanTransaction(final LoanTransaction loanTransaction, final boolean isAccountTransfer,
                final boolean isLoanToLoanTransfer) {}

        @Override
        public void postJournalEntriesForExternalOwnerTransfer(final Loan loan, final Object externalAssetOwnerTransfer,
                final Object previousOwner) {}
    }

    /** There is no entity manager: a flush mode has no effect. */
    public static final class NoFlushMode extends FlushModeHandler {

        @Override
        public <T> T withFlushMode(final FlushModeType flushMode, final Supplier<T> supplier) {
            return supplier.get();
        }
    }

    /** Capitalised income is outside the slice. Its balances are always zero. */
    public static final class NoCapitalizedIncome implements CapitalizedIncomeBalanceService {

        @Override
        public Money calculateCapitalizedIncome(final Loan loan) {
            return Money.zero(loan.getCurrency());
        }

        @Override
        public Money calculateCapitalizedIncomeAdjustment(final Loan loan) {
            return Money.zero(loan.getCurrency());
        }
    }

    /** Saves loans and transactions in the {@link InMemoryStore}. */
    public static final class StoreLoanAccountService implements LoanAccountService {

        private final InMemoryStore store;

        public StoreLoanAccountService(final InMemoryStore store) {
            this.store = store;
        }

        @Override
        public LoanTransaction saveLoanTransactionWithDataIntegrityViolationChecks(final LoanTransaction transaction) {
            return store.saveTransaction(transaction);
        }

        @Override
        public Loan saveAndFlushLoanWithDataIntegrityViolationChecks(final Loan loan) {
            return store.saveLoan(loan);
        }

        @Override
        public Loan saveLoanWithDataIntegrityViolationChecks(final Loan loan) {
            return store.saveLoan(loan);
        }
    }
}

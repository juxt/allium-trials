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

import java.lang.reflect.Field;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.atomic.AtomicLong;
import org.apache.fineract.infrastructure.core.domain.AbstractAuditableWithUTCDateTimeCustom;
import org.apache.fineract.infrastructure.core.domain.AbstractPersistableCustom;
import org.apache.fineract.portfolio.loanaccount.domain.Loan;
import org.apache.fineract.portfolio.loanaccount.domain.LoanCharge;
import org.apache.fineract.portfolio.loanaccount.domain.LoanRepaymentScheduleInstallment;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransaction;
import org.apache.fineract.portfolio.loanaccount.domain.ProgressiveLoanModel;

/**
 * The in-memory stand-in for Fineract's database.
 *
 * Saving an entity gives it what the database and JPA auditing would give it: an id, a created date and a
 * last-modified date. Ids are assigned in save order, and created dates increase by one millisecond per save, so the
 * ordering that Fineract's queries use ({@code ORDER BY dateOf, createdDate, id}) is deterministic.
 *
 * Saving a loan cascades to its schedule, transactions, charges and the other entities Fineract cascades to.
 */
public final class InMemoryStore {

    private final AtomicLong ids = new AtomicLong(1);
    private OffsetDateTime clock = OffsetDateTime.of(2000, 1, 1, 0, 0, 0, 0, ZoneOffset.UTC);
    private final Map<Long, Loan> loans = new LinkedHashMap<>();
    private final Map<Long, ProgressiveLoanModel> modelsByLoanId = new LinkedHashMap<>();

    public synchronized <T extends AbstractPersistableCustom<Long>> T persist(final T entity) {
        if (entity == null) {
            return null;
        }
        if (entity.getId() == null) {
            setField(AbstractPersistableCustom.class, entity, "id", ids.getAndIncrement());
            setField(AbstractPersistableCustom.class, entity, "isNew", false);
        }
        if (entity instanceof AbstractAuditableWithUTCDateTimeCustom<?> auditable) {
            clock = clock.plusNanos(1_000_000);
            if (auditable.getCreatedDate().isEmpty()) {
                auditable.setCreatedDate(clock);
                auditable.setCreatedBy(1L);
            }
            auditable.setLastModifiedDate(clock);
            auditable.setLastModifiedBy(1L);
        }
        return entity;
    }

    public synchronized Loan saveLoan(final Loan loan) {
        persist(loan);
        emptyNullCollections(loan);
        loans.put(loan.getId(), loan);
        persistAll(loan.getLoanTermVariations());
        persistAll(loan.getAllDisbursementDetails());
        persistAll(loan.getLoanCharges());
        persistAll(loan.getRepaymentScheduleInstallments());
        for (final LoanRepaymentScheduleInstallment installment : loan.getRepaymentScheduleInstallments()) {
            persistAll(installment.getInstallmentCharges());
        }
        persistAll(loan.getPaymentAllocationRules());
        persistAll(loan.getCreditAllocationRules());
        if (loan.getLoanInterestRecalculationDetails() != null) {
            persist(loan.getLoanInterestRecalculationDetails());
        }
        for (final LoanTransaction transaction : new ArrayList<>(loan.getLoanTransactions())) {
            saveTransaction(transaction);
        }
        return loan;
    }

    public synchronized LoanTransaction saveTransaction(final LoanTransaction transaction) {
        persist(transaction);
        // A saved transaction belongs to its loan's transaction collection, as it would after the loan is read back.
        final Loan loan = transaction.getLoan();
        if (loan != null && loan.getLoanTransactions().stream().noneMatch(t -> t == transaction)) {
            loan.getLoanTransactions().add(transaction);
        }
        persistAll(transaction.getLoanTransactionToRepaymentScheduleMappings());
        persistAll(transaction.getLoanTransactionRelations());
        persistAll(transaction.getLoanChargesPaid());
        if (transaction.getLoanReAgeParameter() != null) {
            persist(transaction.getLoanReAgeParameter());
        }
        if (transaction.getLoanReAmortizationParameter() != null) {
            persist(transaction.getLoanReAmortizationParameter());
        }
        return transaction;
    }

    public synchronized void saveCharge(final LoanCharge charge) {
        persist(charge);
    }

    public synchronized Optional<Loan> findLoan(final Long id) {
        return Optional.ofNullable(loans.get(id));
    }

    public synchronized List<Loan> loans() {
        return List.copyOf(loans.values());
    }

    public synchronized ProgressiveLoanModel saveModel(final ProgressiveLoanModel model) {
        persist(model);
        modelsByLoanId.put(model.getLoan().getId(), model);
        return model;
    }

    public synchronized Optional<ProgressiveLoanModel> findModelByLoanId(final Long loanId) {
        return Optional.ofNullable(modelsByLoanId.get(loanId));
    }

    public synchronized Long removeModelByLoanId(final Long loanId) {
        return modelsByLoanId.remove(loanId) == null ? 0L : 1L;
    }

    @SuppressWarnings({ "unchecked", "rawtypes" })
    private void persistAll(final Collection<?> entities) {
        if (entities == null) {
            return;
        }
        for (final Object entity : new ArrayList<>(entities)) {
            if (entity instanceof AbstractPersistableCustom persistable) {
                persist(persistable);
            }
        }
    }

    /**
     * A loan read back from the database has empty collections, never null ones. Loan's constructor leaves some null
     * (charges, collateral, officer history), so saving fills them in as a reload would.
     */
    private static void emptyNullCollections(final Object entity) {
        for (final Field field : entity.getClass().getDeclaredFields()) {
            if (!field.isAnnotationPresent(jakarta.persistence.OneToMany.class)
                    && !field.isAnnotationPresent(jakarta.persistence.ManyToMany.class)) {
                continue;
            }
            try {
                field.setAccessible(true);
                if (field.get(entity) == null) {
                    if (java.util.Set.class.isAssignableFrom(field.getType())) {
                        field.set(entity, new java.util.HashSet<>());
                    } else if (List.class.isAssignableFrom(field.getType())) {
                        field.set(entity, new ArrayList<>());
                    }
                }
            } catch (ReflectiveOperationException e) {
                throw new IllegalStateException(e);
            }
        }
    }

    static void setField(final Class<?> owner, final Object target, final String name, final Object value) {
        try {
            final Field field = owner.getDeclaredField(name);
            field.setAccessible(true);
            field.set(target, value);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Cannot set " + owner.getSimpleName() + "." + name, e);
        }
    }
}

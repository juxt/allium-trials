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

import java.lang.reflect.InvocationHandler;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.Comparator;
import java.util.EnumSet;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import org.apache.fineract.infrastructure.codes.domain.CodeValue;
import org.apache.fineract.infrastructure.codes.domain.CodeValueRepository;
import org.apache.fineract.infrastructure.core.domain.ExternalId;
import org.apache.fineract.portfolio.loanaccount.domain.Loan;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransaction;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransactionRepository;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransactionType;
import org.apache.fineract.portfolio.loanaccount.domain.ProgressiveLoanModel;
import org.apache.fineract.portfolio.loanaccount.repository.ProgressiveLoanModelRepository;

/**
 * In-memory implementations of the Spring Data repositories the slice uses.
 *
 * Each repository interface is implemented by a dynamic proxy that forwards a call to the method of the same name and
 * arity on a plain Java object below. A call to any other repository method fails loudly with
 * {@link UnsupportedOperationException}, so a change that starts to rely on a new query shows up at once.
 *
 * The queries follow the JPQL in the repository interfaces. A query sees only saved transactions (those with an id),
 * as the database would.
 */
public final class InMemoryRepositories {

    private InMemoryRepositories() {}

    public static LoanTransactionRepository loanTransactionRepository(final InMemoryStore store) {
        return proxy(LoanTransactionRepository.class, new LoanTransactions(store));
    }

    public static ProgressiveLoanModelRepository progressiveLoanModelRepository(final InMemoryStore store) {
        return proxy(ProgressiveLoanModelRepository.class, new ProgressiveLoanModels(store));
    }

    public static CodeValueRepository codeValueRepository() {
        return proxy(CodeValueRepository.class, new CodeValues());
    }

    @SuppressWarnings("unchecked")
    public static <R> R proxy(final Class<R> repositoryInterface, final Object implementation) {
        final InvocationHandler handler = (proxy, method, args) -> {
            if (method.getDeclaringClass() == Object.class) {
                return switch (method.getName()) {
                    case "toString" -> "InMemory" + repositoryInterface.getSimpleName();
                    case "hashCode" -> System.identityHashCode(proxy);
                    case "equals" -> proxy == args[0];
                    default -> throw new UnsupportedOperationException(method.getName());
                };
            }
            final int arity = args == null ? 0 : args.length;
            for (final Method candidate : implementation.getClass().getDeclaredMethods()) {
                if (candidate.getName().equals(method.getName()) && candidate.getParameterCount() == arity) {
                    candidate.setAccessible(true);
                    try {
                        return candidate.invoke(implementation, args);
                    } catch (InvocationTargetException e) {
                        throw e.getCause();
                    }
                }
            }
            throw new UnsupportedOperationException(
                    "The in-memory " + repositoryInterface.getSimpleName() + " does not implement " + method.getName() + "/" + arity);
        };
        return (R) Proxy.newProxyInstance(repositoryInterface.getClassLoader(), new Class<?>[] { repositoryInterface }, handler);
    }

    /** The types that {@code findNonReversedTransactionsForReprocessingByLoan} leaves out. */
    private static final Set<LoanTransactionType> NOT_REPROCESSED = EnumSet.of(LoanTransactionType.CONTRA,
            LoanTransactionType.MARKED_FOR_RESCHEDULING, LoanTransactionType.ACCRUAL, LoanTransactionType.ACCRUAL_ADJUSTMENT,
            LoanTransactionType.APPROVE_TRANSFER, LoanTransactionType.INITIATE_TRANSFER, LoanTransactionType.REJECT_TRANSFER,
            LoanTransactionType.WITHDRAW_TRANSFER, LoanTransactionType.CAPITALIZED_INCOME_AMORTIZATION,
            LoanTransactionType.CAPITALIZED_INCOME_AMORTIZATION_ADJUSTMENT);

    private static final Comparator<LoanTransaction> DATE_CREATED_ID = Comparator.comparing(LoanTransaction::getTransactionDate)
            .thenComparing(t -> t.getCreatedDate().orElse(null), Comparator.nullsLast(Comparator.naturalOrder()))
            .thenComparing(LoanTransaction::getId, Comparator.nullsLast(Comparator.naturalOrder()));

    static final class LoanTransactions {

        private final InMemoryStore store;

        LoanTransactions(final InMemoryStore store) {
            this.store = store;
        }

        private static Stream<LoanTransaction> saved(final Loan loan) {
            return loan.getLoanTransactions().stream().filter(t -> t.getId() != null);
        }

        LoanTransaction save(final LoanTransaction transaction) {
            return store.saveTransaction(transaction);
        }

        LoanTransaction saveAndFlush(final LoanTransaction transaction) {
            return store.saveTransaction(transaction);
        }

        List<LoanTransaction> findNonReversedTransactionsForReprocessingByLoan(final Loan loan) {
            return saved(loan).filter(LoanTransaction::isNotReversed).filter(t -> !NOT_REPROCESSED.contains(t.getTypeOf()))
                    .sorted(DATE_CREATED_ID).collect(Collectors.toList());
        }

        Optional<LocalDate> findLastTransactionDateForReprocessing(final Loan loan) {
            return saved(loan).filter(LoanTransaction::isNotReversed).filter(t -> !NOT_REPROCESSED.contains(t.getTypeOf()))
                    .map(LoanTransaction::getTransactionDate).max(Comparator.naturalOrder());
        }

        BigDecimal calculateTotalRecoveryPaymentAmount(final Loan loan) {
            return saved(loan).filter(LoanTransaction::isNotReversed).filter(t -> t.getTypeOf() == LoanTransactionType.RECOVERY_REPAYMENT)
                    .map(LoanTransaction::getAmount).reduce(BigDecimal.ZERO, BigDecimal::add);
        }

        boolean existsNonReversedByLoanAndTypeAndAfterDate(final Loan loan, final LoanTransactionType type, final LocalDate date) {
            return saved(loan).filter(LoanTransaction::isNotReversed).anyMatch(t -> t.getTypeOf() == type && t.getTransactionDate().isAfter(date));
        }

        boolean existsNonReversedByLoanAndTypeAndDate(final Loan loan, final LoanTransactionType type, final LocalDate date) {
            return saved(loan).filter(LoanTransaction::isNotReversed).anyMatch(t -> t.getTypeOf() == type && t.getTransactionDate().isEqual(date));
        }

        List<Long> findTransactionIdsByLoan(final Loan loan) {
            return saved(loan).map(LoanTransaction::getId).collect(Collectors.toList());
        }

        List<Long> findReversedTransactionIdsByLoan(final Loan loan) {
            return saved(loan).filter(LoanTransaction::isReversed).map(LoanTransaction::getId).collect(Collectors.toList());
        }

        Optional<LoanTransaction> findByIdAndLoanId(final Long id, final Long loanId) {
            return store.findLoan(loanId).flatMap(loan -> saved(loan).filter(t -> Objects.equals(t.getId(), id)).findFirst());
        }

        Optional<LoanTransaction> findById(final Long id) {
            return store.loans().stream().flatMap(InMemoryRepositories.LoanTransactions::saved).filter(t -> Objects.equals(t.getId(), id))
                    .findFirst();
        }

        Optional<LoanTransaction> findByExternalId(final ExternalId externalId) {
            return store.loans().stream().flatMap(InMemoryRepositories.LoanTransactions::saved)
                    .filter(t -> Objects.equals(t.getExternalId(), externalId)).findFirst();
        }
    }

    static final class ProgressiveLoanModels {

        private final InMemoryStore store;

        ProgressiveLoanModels(final InMemoryStore store) {
            this.store = store;
        }

        Optional<ProgressiveLoanModel> findOneByLoanId(final Long loanId) {
            return store.findModelByLoanId(loanId);
        }

        Optional<ProgressiveLoanModel> findOneByLoan(final Loan loan) {
            return store.findModelByLoanId(loan.getId());
        }

        ProgressiveLoanModel save(final ProgressiveLoanModel model) {
            return store.saveModel(model);
        }

        ProgressiveLoanModel saveAndFlush(final ProgressiveLoanModel model) {
            return store.saveModel(model);
        }

        Long removeByLoanId(final Long loanId) {
            return store.removeModelByLoanId(loanId);
        }

        Boolean hasValidModel(final Long loanId, final String modelVersion) {
            return store.findModelByLoanId(loanId).map(m -> Objects.equals(m.getJsonModelVersion(), modelVersion)).orElse(false);
        }
    }

    /** No code values are configured, so a reason code id never resolves. */
    static final class CodeValues {

        CodeValue findByCodeNameAndId(final String codeName, final Long id) {
            return null;
        }
    }
}

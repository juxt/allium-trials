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

import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Proxy;
import java.time.LocalDate;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicReference;
import org.apache.fineract.infrastructure.businessdate.domain.BusinessDateType;
import org.apache.fineract.infrastructure.codes.domain.CodeValueRepository;
import org.apache.fineract.infrastructure.configuration.domain.ConfigurationDomainService;
import org.apache.fineract.infrastructure.configuration.service.TemporaryConfigurationServiceContainer;
import org.apache.fineract.infrastructure.core.domain.ActionContext;
import org.apache.fineract.infrastructure.core.domain.FineractPlatformTenant;
import org.apache.fineract.infrastructure.core.serialization.FromJsonHelper;
import org.apache.fineract.infrastructure.core.service.ExternalIdFactory;
import org.apache.fineract.infrastructure.core.service.ThreadLocalContextUtil;
import org.apache.fineract.organisation.monetary.domain.MoneyHelper;
import org.apache.fineract.portfolio.loanaccount.domain.DefaultLoanLifecycleStateMachine;
import org.apache.fineract.portfolio.loanaccount.domain.LoanRepaymentScheduleTransactionProcessorFactory;
import org.apache.fineract.portfolio.loanaccount.domain.LoanTransactionRepository;
import org.apache.fineract.portfolio.loanaccount.domain.transactionprocessor.impl.AdvancedPaymentScheduleTransactionProcessor;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.DefaultScheduledDateGenerator;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.LoanScheduleGeneratorFactory;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.LoanScheduleType;
import org.apache.fineract.portfolio.loanaccount.loanschedule.domain.ProgressiveLoanScheduleGenerator;
import org.apache.fineract.portfolio.loanaccount.mapper.LoanMapper;
import org.apache.fineract.portfolio.loanaccount.mapper.LoanTermVariationsMapper;
import org.apache.fineract.portfolio.loanaccount.serialization.LoanApplicationValidator;
import org.apache.fineract.portfolio.loanaccount.serialization.LoanChargeValidator;
import org.apache.fineract.portfolio.loanaccount.serialization.LoanDisbursementValidator;
import org.apache.fineract.portfolio.loanaccount.serialization.LoanDownPaymentTransactionValidator;
import org.apache.fineract.portfolio.loanaccount.serialization.LoanRefundValidator;
import org.apache.fineract.portfolio.loanaccount.service.InterestRefundService;
import org.apache.fineract.portfolio.loanaccount.service.InterestScheduleModelRepositoryWrapperImpl;
import org.apache.fineract.portfolio.loanaccount.service.LoanBalanceService;
import org.apache.fineract.portfolio.loanaccount.service.LoanChargeService;
import org.apache.fineract.portfolio.loanaccount.service.LoanDisbursementService;
import org.apache.fineract.portfolio.loanaccount.service.LoanDownPaymentHandlerServiceImpl;
import org.apache.fineract.portfolio.loanaccount.service.LoanRefundService;
import org.apache.fineract.portfolio.loanaccount.service.LoanScheduleService;
import org.apache.fineract.portfolio.loanaccount.service.LoanTransactionProcessingService;
import org.apache.fineract.portfolio.loanaccount.service.LoanTransactionProcessingServiceImpl;
import org.apache.fineract.portfolio.loanaccount.service.LoanTransactionService;
import org.apache.fineract.portfolio.loanaccount.service.LoanUtilService;
import org.apache.fineract.portfolio.loanaccount.service.ProgressiveLoanInterestScheduleModelParserServiceGsonImpl;
import org.apache.fineract.portfolio.loanaccount.service.ReprocessLoanTransactionsServiceImpl;
import org.apache.fineract.portfolio.loanaccount.service.reaging.LoanReAgingService;
import org.apache.fineract.portfolio.loanaccount.service.reaging.LoanReAgingValidator;
import org.apache.fineract.portfolio.loanaccount.service.reamortization.LoanReAmortizationService;
import org.apache.fineract.portfolio.loanaccount.service.reamortization.LoanReAmortizationValidator;
import org.apache.fineract.portfolio.loanaccount.service.schedule.LoanScheduleComponent;
import org.apache.fineract.portfolio.loanproduct.calc.ProgressiveEMICalculator;
import org.apache.fineract.portfolio.loanproduct.domain.LoanProduct;

/**
 * The loan slice wired together in memory, in place of Fineract's Spring context.
 *
 * Each field is the bean Fineract's Spring configuration would inject, built with the same constructor. The tenant,
 * business date and rounding mode that Fineract sets per request are set on the current thread by
 * {@link #start(LocalDate)} and cleared by {@link #close()}.
 */
public final class InMemoryLoanPlatform implements AutoCloseable {

    public static final String TENANT = "default";

    public final InMemoryStore store = new InMemoryStore();
    public final ConfigurationDomainService configurationDomainService = InMemoryConfiguration.create();
    public final InMemoryServices.NoBusinessEvents businessEventNotifierService = new InMemoryServices.NoBusinessEvents();
    public final InMemoryServices.NoJournalEntries journalEntryPoster = new InMemoryServices.NoJournalEntries();
    public final InMemoryServices.NoFlushMode flushModeHandler = new InMemoryServices.NoFlushMode();
    public final LoanTransactionRepository loanTransactionRepository = InMemoryRepositories.loanTransactionRepository(store);
    public final CodeValueRepository codeValueRepository = InMemoryRepositories.codeValueRepository();
    public final LoanBalanceService loanBalanceService = new LoanBalanceService(new InMemoryServices.NoCapitalizedIncome(),
            flushModeHandler, loanTransactionRepository);
    public final DefaultLoanLifecycleStateMachine loanLifecycleStateMachine = new DefaultLoanLifecycleStateMachine(
            businessEventNotifierService, loanBalanceService);
    public final LoanChargeValidator loanChargeValidator = new LoanChargeValidator(loanTransactionRepository);
    public final ExternalIdFactory externalIdFactory = new ExternalIdFactory(configurationDomainService);
    public final LoanScheduleComponent loanScheduleComponent = new LoanScheduleComponent(loanBalanceService);
    private final AtomicReference<LoanTransactionProcessingService> processingServiceRef = new AtomicReference<>();
    public final LoanChargeService loanChargeService = new LoanChargeService(loanChargeValidator, lazy(LoanTransactionProcessingService.class,
            processingServiceRef), loanLifecycleStateMachine, loanBalanceService);
    public final DefaultScheduledDateGenerator scheduledDateGenerator = new DefaultScheduledDateGenerator();
    public final ProgressiveEMICalculator emiCalculator = new ProgressiveEMICalculator(scheduledDateGenerator);
    public final AdvancedPaymentScheduleTransactionProcessor advancedPaymentScheduleTransactionProcessor = new AdvancedPaymentScheduleTransactionProcessor(
            emiCalculator, unsupported(InterestRefundService.class, "Interest refund is outside the slice"), externalIdFactory,
            loanScheduleComponent, loanChargeValidator, loanBalanceService, loanChargeService, scheduledDateGenerator);
    public final LoanRepaymentScheduleTransactionProcessorFactory transactionProcessorFactory = new LoanRepaymentScheduleTransactionProcessorFactory(
            advancedPaymentScheduleTransactionProcessor, List.of(advancedPaymentScheduleTransactionProcessor));
    public final InterestScheduleModelRepositoryWrapperImpl interestScheduleModelRepositoryWrapper = new InterestScheduleModelRepositoryWrapperImpl(
            InMemoryRepositories.progressiveLoanModelRepository(store), new ProgressiveLoanInterestScheduleModelParserServiceGsonImpl(),
            advancedPaymentScheduleTransactionProcessor, flushModeHandler);
    public final LoanTermVariationsMapper loanTermVariationsMapper = new LoanTermVariationsMapper();
    public final LoanTransactionService loanTransactionService = new LoanTransactionService(loanTransactionRepository);
    public final LoanTransactionProcessingServiceImpl loanTransactionProcessingService = new LoanTransactionProcessingServiceImpl(
            transactionProcessorFactory, loanTermVariationsMapper, interestScheduleModelRepositoryWrapper, loanTransactionService);
    public final InMemoryServices.StoreLoanAccountService loanAccountService = new InMemoryServices.StoreLoanAccountService(store);
    public final ReprocessLoanTransactionsServiceImpl reprocessLoanTransactionsService = new ReprocessLoanTransactionsServiceImpl(
            loanAccountService, loanTransactionProcessingService, interestScheduleModelRepositoryWrapper, loanBalanceService,
            loanTransactionRepository, loanTransactionService, journalEntryPoster, businessEventNotifierService);
    public final ProgressiveLoanScheduleGenerator progressiveLoanScheduleGenerator = new ProgressiveLoanScheduleGenerator(
            scheduledDateGenerator, emiCalculator, interestScheduleModelRepositoryWrapper);
    public final LoanScheduleGeneratorFactory loanScheduleGeneratorFactory = (loanScheduleType, interestMethod) -> {
        if (loanScheduleType != LoanScheduleType.PROGRESSIVE) {
            throw new UnsupportedOperationException("The slice has only the progressive schedule generator");
        }
        return progressiveLoanScheduleGenerator;
    };
    public final LoanUtilService loanUtilService = new LoanUtilService(new InMemoryReferenceData.Currencies(),
            new InMemoryReferenceData.CalendarInstances(), configurationDomainService, new InMemoryReferenceData.Holidays(),
            new InMemoryReferenceData.WorkingDaysStore(), loanScheduleGeneratorFactory, new InMemoryReferenceData.Calendars());
    public final LoanMapper loanMapper = new LoanMapper(loanTermVariationsMapper);
    public final LoanScheduleService loanScheduleService = new LoanScheduleService(loanChargeService, reprocessLoanTransactionsService,
            loanMapper, loanTransactionProcessingService, loanScheduleComponent, loanTransactionRepository, loanUtilService);
    public final LoanRefundValidator loanRefundValidator = new LoanRefundValidator();
    public final LoanRefundService loanRefundService = new LoanRefundService(loanRefundValidator, loanTransactionProcessingService,
            loanLifecycleStateMachine);
    public final LoanDownPaymentTransactionValidator loanDownPaymentTransactionValidator = new LoanDownPaymentTransactionValidator(
            loanBalanceService);
    public final LoanDownPaymentHandlerServiceImpl loanDownPaymentHandlerService = new LoanDownPaymentHandlerServiceImpl(
            loanTransactionRepository, businessEventNotifierService, loanDownPaymentTransactionValidator, loanScheduleService,
            loanRefundService, loanRefundValidator, reprocessLoanTransactionsService, loanTransactionProcessingService,
            loanLifecycleStateMachine, loanBalanceService, loanTransactionService, journalEntryPoster);
    public final LoanDisbursementService loanDisbursementService = new LoanDisbursementService(loanChargeValidator,
            new LoanDisbursementValidator(new LoanApplicationValidator()), loanChargeService, loanBalanceService, journalEntryPoster,
            loanTransactionRepository);
    public final InMemoryLoanAssembler loanAssembler = new InMemoryLoanAssembler(store);
    public final LoanReAgingService loanReAgingService = new LoanReAgingService(loanAssembler,
            new LoanReAgingValidator(loanTransactionRepository, codeValueRepository, new FromJsonHelper()), externalIdFactory,
            businessEventNotifierService, loanTransactionRepository, loanChargeValidator, loanUtilService, loanScheduleService,
            reprocessLoanTransactionsService, codeValueRepository);
    public final LoanReAmortizationService loanReAmortizationService = new LoanReAmortizationService(loanAssembler,
            new LoanReAmortizationValidator(codeValueRepository), externalIdFactory, businessEventNotifierService,
            loanTransactionRepository, loanChargeValidator, reprocessLoanTransactionsService, codeValueRepository, loanScheduleService);
    public final InMemoryLoanWritePlatformService loans;
    public final InMemoryLoanReadService reads = new InMemoryLoanReadService(loanUtilService, loanTransactionProcessingService);

    private final Map<String, LoanProduct> products = new LinkedHashMap<>();

    private InMemoryLoanPlatform(final LocalDate businessDate) {
        processingServiceRef.set(loanTransactionProcessingService);
        progressiveLoanScheduleGenerator.setLoanTransactionProcessingService(loanTransactionProcessingService);
        loans = new InMemoryLoanWritePlatformService(store, loanAssembler, loanUtilService, loanScheduleService, loanScheduleComponent,
                loanDisbursementService, loanDownPaymentHandlerService, loanRefundService, reprocessLoanTransactionsService,
                loanTransactionProcessingService, loanLifecycleStateMachine, loanBalanceService, loanChargeValidator, loanChargeService,
                transactionProcessorFactory, loanReAgingService, loanReAmortizationService, loanAccountService,
                loanTransactionRepository);
        try {
            new TemporaryConfigurationServiceContainer(configurationDomainService).afterPropertiesSet();
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
        ThreadLocalContextUtil.setTenant(new FineractPlatformTenant(1L, TENANT, "Default", "UTC", null));
        ThreadLocalContextUtil.setActionContext(ActionContext.DEFAULT);
        MoneyHelper.initializeTenantRoundingMode(TENANT, 6); // HALF_EVEN, Fineract's default
        setBusinessDate(businessDate);
    }

    /** Starts a platform with an empty store, on the current thread, at the given business date. */
    public static InMemoryLoanPlatform start(final LocalDate businessDate) {
        return new InMemoryLoanPlatform(businessDate);
    }

    /** As "Admin sets the business date": the business date, and the close-of-business date the day before. */
    public void setBusinessDate(final LocalDate businessDate) {
        final HashMap<BusinessDateType, LocalDate> dates = new HashMap<>();
        dates.put(BusinessDateType.BUSINESS_DATE, businessDate);
        dates.put(BusinessDateType.COB_DATE, businessDate.minusDays(1));
        ThreadLocalContextUtil.setBusinessDates(dates);
    }

    public LocalDate businessDate() {
        return ThreadLocalContextUtil.getBusinessDate();
    }

    /** The product with this end-to-end name, created on first use. */
    public LoanProduct product(final String name) {
        return products.computeIfAbsent(name, n -> LoanProducts.get(n).build((long) (products.size() + 1)));
    }

    /** A product built from a definition, registered under the definition's name. */
    public LoanProduct product(final LoanProductDefinition definition) {
        final LoanProduct product = definition.build((long) (products.size() + 1));
        products.put(definition.name, product);
        return product;
    }

    @Override
    public void close() {
        ThreadLocalContextUtil.reset();
    }

    @SuppressWarnings("unchecked")
    private static <T> T lazy(final Class<T> type, final AtomicReference<? extends T> target) {
        return (T) Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[] { type }, (proxy, method, args) -> {
            if (method.getDeclaringClass() == Object.class && method.getName().equals("toString")) {
                return "Lazy" + type.getSimpleName();
            }
            try {
                return method.invoke(target.get(), args);
            } catch (InvocationTargetException e) {
                throw e.getCause();
            }
        });
    }

    @SuppressWarnings("unchecked")
    private static <T> T unsupported(final Class<T> type, final String reason) {
        return (T) Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[] { type }, (proxy, method, args) -> {
            if (method.getDeclaringClass() == Object.class) {
                return method.getName().equals("toString") ? "Unsupported" + type.getSimpleName() : method.invoke(type, args);
            }
            throw new UnsupportedOperationException(reason + ": " + type.getSimpleName() + "." + method.getName());
        });
    }
}

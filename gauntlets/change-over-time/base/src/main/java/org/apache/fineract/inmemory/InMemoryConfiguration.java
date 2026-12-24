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
import org.apache.fineract.infrastructure.configuration.domain.ConfigurationDomainService;

/**
 * The global configuration of a fresh Fineract tenant, as the end-to-end tests set it up. Values come from
 * {@code 0002_initial_data.xml} and the end-to-end global initialiser. Any other configuration lookup fails loudly.
 */
public final class InMemoryConfiguration {

    private InMemoryConfiguration() {}

    private static final Map<String, Object> VALUES = Map.ofEntries( //
            Map.entry("isRescheduleRepaymentsOnHolidaysEnabled", false), //
            Map.entry("allowTransactionsOnHolidayEnabled", false), //
            Map.entry("allowTransactionsOnNonWorkingDayEnabled", false), //
            Map.entry("isSkippingMeetingOnFirstDayOfMonthEnabled", false), //
            Map.entry("retreivePeriodInNumberOfDaysForSkipMeetingDate", 14L), //
            Map.entry("retrievePenaltyWaitPeriod", 2L), //
            Map.entry("isInterestChargedFromDateSameAsDisbursementDate", false), //
            Map.entry("isChangeEmiIfRepaymentDateSameAsDisbursementDateEnabled", true), //
            Map.entry("isFirstRepaymentDateAfterRescheduleAllowedOnHoliday", false), //
            Map.entry("isInterestToBeRecoveredFirstWhenGreaterThanEMI", false), //
            Map.entry("isPrincipalCompoundingDisabledForOverdueLoans", false), //
            Map.entry("isExternalIdAutoGenerationEnabled", false), //
            Map.entry("isPaymentTypeApplicableForDisbursementCharge", false), //
            Map.entry("getAccrualDateConfigForCharge", "due-date"));

    public static ConfigurationDomainService create() {
        return proxy();
    }

    private static ConfigurationDomainService proxy() {
        return (ConfigurationDomainService) java.lang.reflect.Proxy.newProxyInstance(ConfigurationDomainService.class.getClassLoader(),
                new Class<?>[] { ConfigurationDomainService.class }, (p, method, args) -> {
                    if (method.getDeclaringClass() == Object.class) {
                        return switch (method.getName()) {
                            case "toString" -> "InMemoryConfiguration";
                            case "hashCode" -> System.identityHashCode(p);
                            default -> p == args[0];
                        };
                    }
                    if (!VALUES.containsKey(method.getName())) {
                        throw new UnsupportedOperationException("The in-memory configuration has no value for " + method.getName());
                    }
                    return VALUES.get(method.getName());
                });
    }
}

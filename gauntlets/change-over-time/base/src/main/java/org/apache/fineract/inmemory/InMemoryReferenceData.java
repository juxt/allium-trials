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

import java.time.LocalDate;
import java.util.List;
import org.apache.fineract.organisation.holiday.domain.Holiday;
import org.apache.fineract.organisation.monetary.domain.ApplicationCurrency;
import org.apache.fineract.organisation.monetary.domain.MonetaryCurrency;
import org.apache.fineract.organisation.workingdays.domain.RepaymentRescheduleType;
import org.apache.fineract.organisation.workingdays.domain.WorkingDays;
import org.apache.fineract.portfolio.calendar.domain.CalendarInstance;

/**
 * In-memory stand-ins for the reference-data repositories that Fineract reads from its database when it builds a
 * schedule: currencies, calendars, holidays and working days.
 *
 * The values match a fresh Fineract tenant as the end-to-end tests set it up: every day is a working day, there are
 * no holidays, and no loan is linked to a meeting calendar.
 */
public final class InMemoryReferenceData {

    private InMemoryReferenceData() {}

    /** Stand-in for {@code ApplicationCurrencyRepositoryWrapper}. */
    public static final class Currencies {

        public ApplicationCurrency findOneWithNotFoundDetection(final MonetaryCurrency currency) {
            return new ApplicationCurrency(currency.getCode(), currency.getCode(), currency.getDigitsAfterDecimal(),
                    currency.getInMultiplesOf(), "currency." + currency.getCode(), currency.getCode());
        }
    }

    /** Stand-in for {@code CalendarInstanceRepository}. No loan is linked to a calendar. */
    public static final class CalendarInstances {

        public CalendarInstance findCalendarInstanceByEntityId(final Long entityId, final Integer entityTypeId) {
            return null;
        }
    }

    /** Stand-in for {@code CalendarReadPlatformService}. */
    public static final class Calendars {

        public Boolean isCalendarAssociatedWithEntity(final Long entityId, final Long calendarId, final Long entityTypeId) {
            return false;
        }
    }

    /** Stand-in for {@code HolidayRepository}. There are no holidays. */
    public static final class Holidays {

        public List<Holiday> findByOfficeIdAndGreaterThanDate(final Long officeId, final LocalDate date, final Integer status) {
            return List.of();
        }
    }

    /** Stand-in for {@code WorkingDaysRepositoryWrapper}. Every day of the week is a working day. */
    public static final class WorkingDaysStore {

        private final WorkingDays workingDays = new WorkingDays("FREQ=WEEKLY;INTERVAL=1;BYDAY=MO,TU,WE,TH,FR,SA,SU",
                RepaymentRescheduleType.MOVE_TO_NEXT_WORKING_DAY.getValue(), false, false);

        public WorkingDays findOne() {
            return workingDays;
        }
    }
}

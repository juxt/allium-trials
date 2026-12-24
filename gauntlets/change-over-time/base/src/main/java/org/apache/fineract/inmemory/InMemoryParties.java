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
import org.apache.fineract.infrastructure.core.domain.AbstractPersistableCustom;
import org.apache.fineract.infrastructure.core.domain.ExternalId;
import org.apache.fineract.organisation.office.domain.Office;
import org.apache.fineract.portfolio.client.domain.Client;
import org.apache.fineract.portfolio.client.domain.ClientStatus;

/** The head office and an active client, as a fresh end-to-end tenant has after "Admin creates a client". */
public final class InMemoryParties {

    private InMemoryParties() {}

    public static Office headOffice(final InMemoryStore store) {
        final Office office = Office.headOffice("Head Office", LocalDate.of(2009, 1, 1), ExternalId.empty());
        store.persist(office);
        return office;
    }

    public static Client client(final InMemoryStore store) {
        final Office office = headOffice(store);
        final Client client = Client.instance(null, ClientStatus.ACTIVE, office, null, null, "Test", null, "Client", null,
                LocalDate.of(2020, 1, 1), LocalDate.of(2020, 1, 1), ExternalId.empty(), null, null, null, LocalDate.of(2020, 1, 1), null,
                null, null, null, null, null, null, false);
        store.persist(client);
        return client;
    }

    static Long idOf(final AbstractPersistableCustom<Long> entity) {
        return entity.getId();
    }
}

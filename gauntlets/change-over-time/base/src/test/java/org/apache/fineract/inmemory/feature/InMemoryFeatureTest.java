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
package org.apache.fineract.inmemory.feature;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Stream;
import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.DynamicContainer;
import org.junit.jupiter.api.DynamicNode;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.TestFactory;

/**
 * Runs the end-to-end features in {@code src/test/resources/features} against the in-memory slice. Each scenario is one
 * test. A scenario that uses a step the slice cannot serve is skipped, not failed.
 *
 * Set the system property {@code features.dir} to run the features of another directory instead.
 */
class InMemoryFeatureTest {

    /** Appends one line per scenario to the file named by the system property {@code features.report}, if set. */
    private static synchronized void report(final String line) {
        final String report = System.getProperty("features.report", "");
        if (report.isEmpty()) {
            return;
        }
        try {
            Files.writeString(Paths.get(report), line + System.lineSeparator(), java.nio.file.StandardOpenOption.CREATE,
                    java.nio.file.StandardOpenOption.APPEND);
        } catch (IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
    }

    @TestFactory
    Stream<DynamicNode> features() throws IOException {
        final Path dir = Paths.get(System.getProperty("features.dir", "src/test/resources/features"));
        final List<DynamicNode> nodes = new ArrayList<>();
        if (!Files.isDirectory(dir)) {
            return Stream.empty();
        }
        try (Stream<Path> files = Files.list(dir)) {
            for (final Path file : files.filter(f -> f.toString().endsWith(".feature")).sorted().toList()) {
                final FeatureFile feature = FeatureFile.parse(file);
                final List<DynamicNode> scenarios = new ArrayList<>();
                for (final FeatureFile.Scenario scenario : feature.scenarios()) {
                    scenarios.add(DynamicTest.dynamicTest(scenario.name() + " [line " + scenario.line() + "]", () -> {
                        final FeatureRunner runner = new FeatureRunner();
                        String outcome = "PASS";
                        try {
                            runner.run(scenario);
                        } catch (FeatureRunner.UnsupportedStep e) {
                            outcome = "SKIP\t" + e.getMessage();
                            Assumptions.abort("unsupported: " + e.getMessage());
                        } catch (AssertionError e) {
                            outcome = "FAIL\t" + String.valueOf(e.getMessage()).replace('\n', ' ');
                            throw e;
                        } finally {
                            runner.close();
                            report(file.getFileName() + "\t" + scenario.line() + "\t" + scenario.name() + "\t" + outcome);
                        }
                    }));
                }
                nodes.add(DynamicContainer.dynamicContainer(file.getFileName().toString(), scenarios));
            }
        }
        return nodes.stream();
    }
}

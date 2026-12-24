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
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * A Gherkin feature file, parsed into scenarios and steps with their data tables. Only what Fineract's end-to-end
 * features use: tags, Background, Scenario and step tables. Scenario Outline is not supported.
 */
public record FeatureFile(String name, Path path, List<Scenario> scenarios) {

    public record Step(String keyword, String text, List<List<String>> table, int line) {

        @Override
        public String toString() {
            return keyword + " " + text + " (line " + line + ")";
        }
    }

    public record Scenario(String name, List<String> tags, List<Step> steps, int line) {}

    public static FeatureFile parse(final Path path) throws IOException {
        final List<String> lines = Files.readAllLines(path, StandardCharsets.UTF_8);
        String featureName = path.getFileName().toString();
        final List<Step> background = new ArrayList<>();
        final List<Scenario> scenarios = new ArrayList<>();
        List<Step> current = null;
        List<String> pendingTags = new ArrayList<>();
        String scenarioName = null;
        int scenarioLine = 0;
        List<String> scenarioTags = List.of();
        List<Step> scenarioSteps = null;
        for (int i = 0; i < lines.size(); i++) {
            final String line = lines.get(i).trim();
            if (line.isEmpty() || line.startsWith("#")) {
                continue;
            }
            if (line.startsWith("@")) {
                pendingTags.addAll(Arrays.asList(line.split("\\s+")));
                continue;
            }
            if (line.startsWith("Feature:")) {
                featureName = line.substring("Feature:".length()).trim();
                pendingTags = new ArrayList<>();
                continue;
            }
            if (line.startsWith("Background:")) {
                current = background;
                continue;
            }
            if (line.startsWith("Scenario:") || line.startsWith("Scenario Outline:")) {
                if (scenarioName != null) {
                    scenarios.add(new Scenario(scenarioName, scenarioTags, merge(background, scenarioSteps), scenarioLine));
                }
                scenarioName = line.substring(line.indexOf(':') + 1).trim();
                if (line.startsWith("Scenario Outline:")) {
                    scenarioName = "[outline] " + scenarioName;
                }
                scenarioLine = i + 1;
                scenarioTags = pendingTags;
                pendingTags = new ArrayList<>();
                scenarioSteps = new ArrayList<>();
                current = scenarioSteps;
                continue;
            }
            if (line.startsWith("Examples:")) {
                current = new ArrayList<>();
                continue;
            }
            if (line.startsWith("|")) {
                if (current == null || current.isEmpty()) {
                    continue;
                }
                final Step last = current.get(current.size() - 1);
                last.table().add(row(line));
                continue;
            }
            final int space = line.indexOf(' ');
            if (space > 0 && current != null) {
                current.add(new Step(line.substring(0, space), line.substring(space + 1).trim(), new ArrayList<>(), i + 1));
            }
        }
        if (scenarioName != null) {
            scenarios.add(new Scenario(scenarioName, scenarioTags, merge(background, scenarioSteps), scenarioLine));
        }
        return new FeatureFile(featureName, path, scenarios);
    }

    private static List<Step> merge(final List<Step> background, final List<Step> steps) {
        final List<Step> all = new ArrayList<>(background);
        all.addAll(steps);
        return all;
    }

    /** A table row; an empty cell is null, as Cucumber's {@code DataTable.asLists()} gives it. */
    private static List<String> row(final String line) {
        final String inner = line.substring(1, line.lastIndexOf('|'));
        final List<String> cells = new ArrayList<>();
        for (final String cell : inner.split("\\|", -1)) {
            final String trimmed = cell.trim();
            cells.add(trimmed.isEmpty() ? null : trimmed);
        }
        return cells;
    }
}

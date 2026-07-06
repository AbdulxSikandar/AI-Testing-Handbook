package ai;

import com.microsoft.playwright.Locator;
import com.microsoft.playwright.Page;
import com.microsoft.playwright.options.AriaRole;

import java.util.List;
import java.util.Optional;

/**
 * LocatorHealer attempts to resolve a UI element using a prioritized list of
 * strategies, falling back progressively from the most stable to the most
 * fragile. This is the "self-healing" mechanism referenced in Part VI/Ch.69:
 * when a primary locator stops matching (e.g., after a Lightning UI change),
 * the healer tries alternate, semantically-equivalent locators before
 * failing the test outright.
 *
 * Healing events are recorded so a human can review "did the healer guess
 * right?" after the fact — silent healing without a record defeats the
 * point of self-healing (see Handbook Part VI, "trust but verify AI
 * locator decisions").
 */
public class LocatorHealer {

    private final Page page;
    private final HealingLog healingLog;

    public LocatorHealer(Page page, HealingLog healingLog) {
        this.page = page;
        this.healingLog = healingLog;
    }

    /**
     * Resolve an element using a descriptor that carries multiple candidate
     * strategies. Strategies are tried in order; the first one that matches
     * exactly one visible element wins.
     */
    public Locator resolve(ElementDescriptor descriptor) {
        List<LocatorStrategy> strategies = descriptor.strategies();

        for (int i = 0; i < strategies.size(); i++) {
            LocatorStrategy strategy = strategies.get(i);
            Optional<Locator> match = tryStrategy(strategy);
            if (match.isPresent()) {
                if (i > 0) {
                    // A non-primary strategy matched: this is a "heal" event.
                    healingLog.record(new HealEvent(
                            descriptor.name(),
                            strategies.get(0).describe(),
                            strategy.describe(),
                            i
                    ));
                }
                return match.get();
            }
        }

        throw new ElementNotFoundException(
                "No strategy matched for element '" + descriptor.name() +
                "' after trying " + strategies.size() + " candidate locators. " +
                "See HealingLog for attempted strategies.");
    }

    private Optional<Locator> tryStrategy(LocatorStrategy strategy) {
        try {
            Locator candidate = strategy.build(page);
            // A "real" match must resolve to exactly one visible element;
            // zero or many matches are treated as a miss, not a partial hit.
            if (candidate.count() == 1 && candidate.isVisible()) {
                return Optional.of(candidate);
            }
        } catch (Exception e) {
            // Any Playwright exception (e.g., invalid selector) counts as a miss.
        }
        return Optional.empty();
    }

    // ---- Strategy definitions -------------------------------------------

    public interface LocatorStrategy {
        Locator build(Page page);
        String describe();
    }

    public static LocatorStrategy byRole(AriaRole role, String name) {
        return new LocatorStrategy() {
            public Locator build(Page page) {
                return page.getByRole(role, new Page.GetByRoleOptions().setName(name));
            }
            public String describe() { return "role=" + role + ",name=" + name; }
        };
    }

    public static LocatorStrategy byTestId(String testId) {
        return new LocatorStrategy() {
            public Locator build(Page page) { return page.getByTestId(testId); }
            public String describe() { return "testId=" + testId; }
        };
    }

    public static LocatorStrategy byLabel(String label) {
        return new LocatorStrategy() {
            public Locator build(Page page) { return page.getByLabel(label); }
            public String describe() { return "label=" + label; }
        };
    }

    public static LocatorStrategy byCss(String css) {
        return new LocatorStrategy() {
            public Locator build(Page page) { return page.locator(css); }
            public String describe() { return "css=" + css; }
        };
    }

    // ---- Supporting types --------------------------------------------------

    public record ElementDescriptor(String name, List<LocatorStrategy> strategies) {}

    public record HealEvent(String elementName, String primaryStrategy,
                             String matchedStrategy, int fallbackDepth) {}

    public static class HealingLog {
        private final List<HealEvent> events = new java.util.ArrayList<>();

        public void record(HealEvent event) {
            events.add(event);
            System.out.printf(
                "[LocatorHealer] Healed '%s': primary '%s' failed, matched '%s' (fallback depth %d)%n",
                event.elementName(), event.primaryStrategy(), event.matchedStrategy(), event.fallbackDepth());
        }

        public List<HealEvent> getEvents() { return events; }

        /** Flag elements that heal repeatedly — a signal the primary locator needs updating. */
        public List<String> elementsNeedingReview(int minHealCount) {
            java.util.Map<String, Long> counts = new java.util.HashMap<>();
            for (HealEvent e : events) {
                counts.merge(e.elementName(), 1L, Long::sum);
            }
            return counts.entrySet().stream()
                    .filter(entry -> entry.getValue() >= minHealCount)
                    .map(java.util.Map.Entry::getKey)
                    .toList();
        }
    }

    public static class ElementNotFoundException extends RuntimeException {
        public ElementNotFoundException(String message) { super(message); }
    }
}

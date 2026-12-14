# Collective Attention and Intelligence Research (CAIR)

**Hacker News pilot · December 14, 2026 · Research discussion draft**

Can we separate the value of a story, the interest it generates among readers, and the influence of the platform that distributes it?

The pilot suggests a useful starting point. Stories gaining points quickly tended to stay on the front page longer. Stories receiving comments had a higher observed departure rate. The sample is small, and neither relationship establishes causation. The most useful next measurement is what happens to engagement after a story disappears.

## 1. Why do some stories sink faster than others?

| Possible influence | Examples | What we can observe |
|---|---|---|
| Natural decay | Time since submission | Displayed age |
| Popularity | Points, comments, growth rates | Counts while the story is visible |
| Competition | New stories and competing topics | Changes among the first 30 positions |
| Content | Topic, novelty, technical depth, framing | Titles and domains, with further interpretation through human and model annotations |
| Platform intervention | Flags, penalties and moderation | Generally hidden |

The [Hacker News FAQ](https://news.ycombinator.com/newsfaq.html) describes a basic ranking formula in which points are divided by a power of elapsed time. It also lists flags, anti-abuse measures, demotion of overheated discussions, account or site weighting, and moderator action.

Rank is relative. A story can gain points yet lose positions when other stories gain faster. We can estimate how often stories depart under comparable conditions and examine surprises. A large prediction error alone cannot identify moderation.

### Case A — A sudden disappearance from fourth place

[Why birth rates are falling](https://news.ycombinator.com/item?id=50892425)

| Minutes since first observed | Rank | Points | Comments |
|---:|---:|---:|---:|
| 0 | 12 | 3 | 0 |
| 2 | 10 | 4 | 1 |
| 4 | 10 | 5 | 1 |
| 6 | 7 | 9 | 3 |
| 8 | 6 | 12 | 4 |
| 10 | 6 | 13 | 11 |
| 12 | 6 | 16 | 14 |
| 14 | 5 | 20 | 25 |
| 16 | 4 | 23 | 32 |
| 18 | Off page | Unknown | Unknown |

The story rose eight positions in 16 minutes. In the last two minutes of visibility it gained another three points and seven comments. It was absent at the next poll and never reappeared during the remaining observation period. The abrupt change warrants investigation. We cannot tell whether it moved to page two, was removed, or experienced another adjustment.

### Case B — A two-minute absence followed by a return to third place

[Ask HN: What Are You Working On?](https://news.ycombinator.com/item?id=50880426)

| Minutes since first observed | Rank | Points | Comments |
|---:|---:|---:|---:|
| 16 | 8 | 22 | 30 |
| 18 | 8 | 23 | 33 |
| 20 | 8 | 25 | 37 |
| 22 | Off page | Unknown | Unknown |
| 24 | 3 | 26 | 48 |
| 26 | 3 | 29 | 52 |
| 28 | 3 | 32 | 53 |

One missing snapshot would have ended the story's measured lifetime just before it returned five positions higher. Keep the two-minute interval and distinguish gradual decline, abrupt drops, temporary absences, re-entry and sustained departures. The exact time of any transition lies between polls.

## 2. How do popularity and story characteristics relate to sinking speed?

### Pilot design

The analysis used the December 12–14 UTC sample from the measurement pilot on 104. Replaying the archived HTML recovered 43 previously rejected pages. That produced 278 distinct non-job stories. Recovery cannot reconstruct polls skipped during backoff.

For each story, use the first observed appearance following a valid absence. Exclude stories already visible at startup and first sightings immediately following a gap. Require continuous visibility through the first ten minutes. Measure point and comment growth over those ten minutes and record rank at minute ten.

Look for a first absence in the **following 30 minutes** that begins a run of at least three consecutive missing snapshots. Allow two more polls to confirm departures near the horizon. Exclude incomplete follow-up and gaps. This leaves **168 eligible stories and 28 sustained departures (16.7%)**. These results apply to ten-minute survivors. A separate study should include stories that vanish earlier.

### Rank at minute ten

| Rank | Stories | Sustained departures | Departure rate |
|---|---:|---:|---:|
| 1–10 | 48 | 3 | 6.3% |
| 11–20 | 65 | 7 | 10.8% |
| 21–25 | 33 | 8 | 24.2% |
| 26–30 | 22 | 10 | 45.5% |

Proximity to the bottom of the page is a strong baseline. A one-position decline from rank 30 causes an exit. The same decline from rank 4 leaves a story prominently visible. Measure rank loss and departure separately.

### Engagement during the first ten minutes

| Measure | Growth | Stories | Sustained departures | Departure rate |
|---|---|---:|---:|---:|
| Points | 0–1 | 69 | 16 | 23.2% |
| Points | 2 or more | 99 | 12 | 12.1% |
| Comments | None | 98 | 13 | 13.3% |
| Comments | 1 or more | 70 | 15 | 21.4% |

The two pairs of rows describe the same 168 stories. Faster point growth was associated with an 11.1 percentage point lower departure rate. Stories receiving comments had an 8.1 percentage point higher rate.

### Comparing similar rank and age groups

Group stories into five-position rank bands and three displayed-age groups at minute ten (under one hour, one to three hours, and three hours or more, with exactly three hours in the last group). Within each comparison, retain only groups containing both activity levels. Weight each group's two rates equally across the two arms using the common weight n_low × n_high / (n_low + n_high).

| Comparison | Stories in overlapping groups | Lower activity | Higher activity |
|---|---:|---:|---:|
| Points gained, 0–1 versus 2 or more | 117 | 27.8% | 12.7% |
| Comments gained, none versus 1 or more | 163 | 13.6% | 21.7% |

The direction persisted in these exploratory comparisons. Each comparison uses its own subset. The analysis has yet to adjust for point and comment growth together, topic, time of day or common news events. Rank at minute ten may itself reflect earlier engagement. These estimates do not show that commenting causes a penalty.

### Keep appreciation and discussion separate

For observed time windows, calculate the following features using only information available at the prediction time.

| Feature | Definition | Interpretation |
|---|---|---|
| Point velocity | Δpoints / Δminutes | Rate of visible point accumulation |
| Comment velocity | Δcomments / Δminutes | Rate of discussion growth |
| Relative discussion intensity | Δcomments / (Δpoints + 1) | Discussion per incremental point, with a small-count adjustment |
| Point acceleration | Change in point velocity / elapsed minutes | Whether momentum is increasing |

Flag negative count changes separately. The discussion ratio is unstable for small point gains and undefined at a gain of −1. Retain the underlying counts and calculate the ratio only for nonnegative point growth.

| | Low comment velocity | High comment velocity |
|---|---|---|
| High point velocity | Quiet appreciation | Broad engagement |
| Low point velocity | Limited attention | Discussion-heavy |

A discussion-heavy story could provoke disagreement, invite advice or raise a difficult question. Reading a sample of the comments would help distinguish these explanations.

## 3. How should we measure what a story is about?

Use three complementary layers. Preserve each title version and classify it using only text available at that time. Keep points, comments, ranking and future outcomes hidden during annotation.

### A. Subject and relationships

Start with a lightweight, multi-label ontology covering AI, programming, economics, mathematics, geopolitics, corporate behavior, social issues, health, science and entrepreneurship. Record entities, event types and relationships separately. A story can concern AI, copyright and consumer rights at once.

Use embeddings to discover related titles and emerging clusters. Review new concepts, define inclusion and exclusion examples, assign stable IDs and version the vocabulary. Freeze the definitions for each evaluation period.

### B. Potential human interests

| Dimension | Question for the reviewer |
|---|---|
| Curiosity | Does the headline invite discovery? |
| Utility | Does it address a practical problem? |
| Opportunity | Is there a potential economic or professional advantage? |
| Threat | Does it describe a potential loss or danger? |
| Fairness | Does it allege injustice or exploitation? |
| Identity | Does it invoke personal or group identity? |
| Status | Does it emphasize competition, recognition or prestige? |
| Autonomy | Does it concern control, freedom or ownership? |
| Nostalgia | Does it invoke a shared past? |
| Moral conflict | Does it present competing ethical values? |

These dimensions describe possible appeals in the text. Actual reader motivation remains unknown.

### C. Presentation and context

Measure technical depth, explicit conflict, emotional framing, accessibility, evidence signals, actionability, timeliness and unexpectedness. Use embedding similarity to estimate novelty against earlier distinct stories and topic competition among current peers. Keep incomplete history visible in the data.

For example, an AI model release and an allegation of misconduct by an AI company share a broad topic. The first might emphasize utility and discovery. The second might emphasize fairness and conflict. Test whether these dimensions explain additional variation beyond the AI label.

**Current limitation.** In the first LLM pilot, 31 of 41 responses passed structural checks, but all 31 lacked numerical scores for specialist knowledge, conflict and practical orientation. No validated response assigned the AI topic. The pilot cannot establish topic effects yet. Build a human-reviewed benchmark, test scoring and topic assignment separately, and audit the model's abstentions before scaling up.

Compare models in chronological order. Start with rank, age, prior engagement and turnover. Add title features, ontology labels, human-interest scores and embedding context in stages. Evaluate held-out Brier scores, calibration and coverage. Keep repeated versions of a story together and measure uncertainty across days as the dataset grows.

## 4. Do popularity and sinking speed reflect public interest?

The current sample measures a selected portion of HN reader activity. It cannot establish wider public opinion. Distinguish five related quantities.

| Interest | Meaning |
|---|---|
| Intrinsic appeal | How people might respond under comparable exposure |
| Expressed interest | Observed votes and comments |
| Platform-amplified interest | Engagement generated by additional visibility |
| Platform-selected interest | What survives ranking and moderation |
| Wider public interest | Attention outside the HN audience |

### The strange loop of collective attention

```mermaid
flowchart TD
    A["Reader interest"] --> B["Votes and discussion"]
    B --> C["Ranking decisions"]
    C --> D["Visibility"]
    D --> E["Readers reached"]
    E --> B
    B --> F["Possible flags or heated discussion"]
    F --> C
    G["Competing stories"] --> C
    H["Story age"] --> C
```

Ranking helps create the engagement it then uses as a signal. An early advantage can generate more visibility and further engagement. A decline can deprive an otherwise appealing story of readers. The loop makes popularity difficult to interpret without exposure data.

### Estimating interest relative to expected engagement

Fit separate models for point and comment growth using historical rank, age, time of day, recent rank trajectory and page turnover. Compare actual growth with expected growth over the same interval. For illustration, divide actual point gain by expected point gain.

| Illustrative story | Rank | Actual gain | Expected gain | Ratio |
|---|---:|---:|---:|---:|
| A | 1 | 40 | 50 | 0.80 |
| B | 10 | 15 | 10 | 1.50 |
| C | 25 | 8 | 2 | 4.00 |

Story C merits a closer look despite its smaller absolute gain. Guard against tiny denominators, inspect uncertainty and compare against simple residuals. Without impression data, this is a rank-adjusted proxy. Validate broader appeal against independent sources before generalizing.

## 5. Can we harvest collective intelligence?

Collective attention tells us what attracts readers. Collective judgment concerns what readers consider valuable. Collective intelligence becomes useful when combining observations helps us discover, understand or predict something we can verify independently.

### Emerging technology discovery

Look for growing submission frequency, increasing engagement relative to visibility, more independent sources and sustained attention over several days. Group repeated coverage of one announcement together. Candidate domains include local inference, programming languages, database architectures, robotics and positioning technologies. Test whether early signals precede independent adoption measures.

### Business opportunity discovery

Extract recurring complaints about cost, missing integrations, unmet requirements and repeated workarounds. Group them by problem and affected audience. A possible screening formula combines demand, persistence, unmet need and audience breadth. Define each factor before combining them. Validate promising problems through direct user interviews or evidence of willingness to pay.

### Overlooked information

Build a daily reading list of stories with high point growth relative to rank, novel subject matter and unexpectedly rapid disappearance. Include the reason each story was selected and its subsequent trajectory. Compare the usefulness of this list with a simple highest-points list using blinded reader ratings.

### Knowledge from discussion

Extract first-hand experience, counterarguments, failure cases, alternatives, implementation details and unresolved questions. Link each claim to its source comment and record supporting and conflicting evidence. Distinguish independent corroboration from repeated claims. Preserve uncertainty when the discussion provides no resolution.

### Investment research

Test whether developer interest precedes adoption, product dissatisfaction precedes business deterioration, or unusual technical discussion precedes changes in trading activity. Timestamp signals when they become available, control for public announcements and compare with independent outcomes on later dates. These are research hypotheses. The pilot establishes no tradable advantage.

## 6. What should we collect next?

| Priority | Additional data | Research purpose |
|---|---|---|
| Existing | Two-minute front-page snapshots | Rank, turnover and survival |
| Very high | Post-exit points and comments | Determine whether engagement continues after departure |
| Very high | New submissions, including those that never reach page one | Study selection into the front page |
| High | Article metadata and summaries with retrieval times | Resolve ambiguous titles and improve classification |
| High | Comment text and timestamps | Recover claims, experiences and discussion dynamics |
| Later | Other platforms and independent outcomes | Test generalizability and predictive usefulness |

**First extension.** Run a separate process using the [official Hacker News API](https://github.com/HackerNews/API) to follow departed stories for 24 hours. Save the observation time, points, comment counts and available item status. Continue tracking re-entries through the front-page collector. Compare engagement before and after departure with similar stories that stayed visible. Preserve missing data as unknown.

The birth-rate story illustrates the question. Did discussion stop when visibility fell, continue among readers already engaged, or accelerate through other channels? A present-day total cannot reconstruct a missing historical trajectory, so this measurement should begin prospectively.

## 7. Research roadmap

| Phase | Objective | Evidence of progress |
|---|---|---|
| 1 | Collect ranking, popularity and survival data | Audited snapshots, recovered pages and explicit gaps |
| 2 | Establish baseline ranking dynamics | Departure probabilities and replayable surprising cases |
| 3 | Build reliable semantic measurements | Human-reviewed benchmark and versioned ontology |
| 4 | Estimate interest relative to visibility | Calibrated predictions of expected engagement |
| 5 | Discover emerging and overlooked topics | Reading lists compared with simple baselines |
| 6 | Extract knowledge from discussions | Claims tied to evidence and counterarguments |
| 7 | Validate collective intelligence | Independent outcomes evaluated on future data |

Phases 2 and 3 can proceed independently. Keep collecting at two-minute intervals while adding post-exit tracking. The strongest test of the project will be whether the resulting system repeatedly identifies useful information before it becomes widely popular or after it disappears from view.

---

**Provenance.** The tables in Sections 1 and 2 use the local Hacker News pilot snapshots. The comparison in Section 4 is hypothetical. The semantic dimensions, applications and roadmap are research proposals. The companion [story measurement plan](../HN_STORY_MEASUREMENT_PLAN.md) describes the original pipeline design. For deployment, the collector runs on **104**.

#  Coordinator and Subagents

Goal: demonstrate selective delegation, parallel vs sequential work, explicit task handoff, isolated context and synthesis. Target: 5–10 minutes, depending on API latency.

## Before class
Start the app using README.md. Check one live search with your account. Open the UI and the `prompts/` directory in your editor. Each specialist is just a Claude invocation with its own system prompt and fresh messages. Show the short prompts and tiny fictional data files. Explain that the coordinator sees tool descriptions; specialists see only their own task and assigned data.

## Demo 1 — Selective invocation
Select **Selective delegation**, then Run research.

Prompt: Research current enterprise AI coding assistant trends using public web sources only.

Expected: coordinator invokes Web Research only, receives brief results and synthesizes. Other cards remain Not invoked. Expand the Web Research card to show its assigned task, prompt and output. Point out `tool_use`, `tool_result` (returned by the application) and `end_turn` in the workflow; the trace displays the API stop reasons.

Talk track: We expose agents as tools. The coordinator decides which specialist to call, rather than running all agents by default.

## Demo 2 — Parallel execution
Select **Parallel execution**, then Run research.

Prompt: Assess enterprise AI coding assistants using public web trends, our internal research notes and sample competitor data.

Expected: a single coordinator tool-use response contains three calls. All specialists start concurrently; completion times differ. Show the batch event and overlapping start/end events. The final coordinator call receives their findings and creates a concise report. The internal and competitor evidence is fictional.

Talk track: Independent tasks can run concurrently. The coordinator must wait for the required results before synthesis. Each specialist has separate context.

## Demo 3 — Sequential execution
Select **Sequential dependency**, then Run research.

Prompt: First analyze internal research notes to identify the top opportunities. Then use public web research to validate those specific findings.

Expected: Document Analysis runs first. Its findings return to the coordinator. The next round invokes Web Research with specific opportunities copied into the assigned task. Expand the two cards and compare the tasks and timestamps. Competitor Analysis should remain unused.

Talk track: When the second agent needs the first agent's findings, execution must be sequential. Handoffs need explicit context. Subagents do not share conversation history automatically.

## Exam takeaways
- Coordinator selects, decomposes and synthesizes; specialists execute bounded tasks.
- Independent tasks can run in parallel; dependent tasks must wait.
- A handoff should carry the objective and necessary evidence, not rely on shared implicit context.
- The application implements tool dispatch and enforces execution budgets; the model makes delegation decisions.
- Prompt instructions influence model routing but are not deterministic guarantees. If the model chooses an unexpected route, show the actual trace and explain the distinction. Do not claim the expected route ran if it did not.
- A short or failed search is not proof of a market claim. Show limitations instead of inventing data.

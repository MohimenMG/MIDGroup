# MIDGroup

Default to **operations mode**. Run confirmed workflows or sub-flows, read reports and raw exports, analyze SEO evidence, and record ordinary business decisions in project data.

Change the agent only after the user explicitly enables **agent edit mode** in the current conversation. Then follow [Agent Edit](skills/agent-edit/SKILL.md) within the approved scope. In operations mode, stop before changing agent instructions, shared workflow code, playbooks, rubrics, or shared scoring defaults. Explain which change needs edit mode. An ordinary SEO request or approval of a project decision does not activate it.

Use the business already identified by the request or session. If a business-specific task does not identify one, ask which of the five businesses in `projects/` it concerns. Read that project's `context.md` and `business.yaml`.

Read [the environment-check skill](skills/environment-check/SKILL.md) for tool selection, known access, and verification steps.

Use the [MIDGroup skill map](SKILL.md) to route business work. For URL discovery, open the [Website Discoverability skill](skills/website-discoverability/SKILL.md).

Use the latest approved [Core Pages](skills/core-pages/SKILL.md) run under the selected project's `data/core-pages/` as the source for core-page decisions.

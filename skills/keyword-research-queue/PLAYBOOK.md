# Playbook

Use the [keyword research command](../../tools/README.md#keyword-research) to import page metrics, record the reviewed values, and produce shortlisted_urls.csv and research_queue.csv. Inspect page-level coverage and the next batch in the run manifest. Keep all approved core URLs first, ten per batch by default, with a user-specified override. Review each batch before opening the next one. After core, ask for the optional batch size or stop.

Independent check: MID's offline replay verified 10 then 7 core URLs and an optional batch-size override. Confirm that each URL occurs once in the queue and accepted batch membership remains pinned on resume.

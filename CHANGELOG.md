# Changelog

## [0.100.0](https://github.com/lazynet/lazy-harness/compare/v0.99.1...v0.100.0) (2026-12-22)


### ⚠ BREAKING CHANGES

* drop the selftest --fix flag that never repaired anything ([#624](https://github.com/lazynet/lazy-harness/issues/624))

### Bug Fixes

* count a restated learning's age from its last restatement ([#623](https://github.com/lazynet/lazy-harness/issues/623)) ([a350270](https://github.com/lazynet/lazy-harness/commit/a350270093f38cb070a2dbd3822e863fb334fcc6))
* drop the selftest --fix flag that never repaired anything ([#624](https://github.com/lazynet/lazy-harness/issues/624)) ([50ca99c](https://github.com/lazynet/lazy-harness/commit/50ca99c102caa5c5c504aee1a48d692703c4945c))


### Documentation

* use neutral profile names in the examples ([#625](https://github.com/lazynet/lazy-harness/issues/625)) ([42f1237](https://github.com/lazynet/lazy-harness/commit/42f12379ba7db996715188ee29a995c72d0145c1))

## [0.99.1](https://github.com/lazynet/lazy-harness/compare/v0.99.0...v0.99.1) (2026-12-22)


### Bug Fixes

* recognise a Codex handoff whose rollout was compressed ([#620](https://github.com/lazynet/lazy-harness/issues/620)) ([bf9a05f](https://github.com/lazynet/lazy-harness/commit/bf9a05f3ad836540c1e3915aeeddabae146d81ce))


### Documentation

* close the open coherence drift entries ([#621](https://github.com/lazynet/lazy-harness/issues/621)) ([c7e0023](https://github.com/lazynet/lazy-harness/commit/c7e00236fb3ca37915536d0ff9f5a458334c4082))

## [0.99.0](https://github.com/lazynet/lazy-harness/compare/v0.98.0...v0.99.0) (2026-12-22)


### Features

* read Codex rollouts compressed to .jsonl.zst ([#618](https://github.com/lazynet/lazy-harness/issues/618)) ([10cfe62](https://github.com/lazynet/lazy-harness/commit/10cfe62722eeb70fa66dcec7ac0812e15d844a06))

## [0.98.0](https://github.com/lazynet/lazy-harness/compare/v0.97.1...v0.98.0) (2026-12-22)


### Features

* record reasoning effort in metrics and group status by it ([#616](https://github.com/lazynet/lazy-harness/issues/616)) ([7b5d48f](https://github.com/lazynet/lazy-harness/commit/7b5d48f91241ddd13953d71437192d4c08370039))

## [0.97.1](https://github.com/lazynet/lazy-harness/compare/v0.97.0...v0.97.1) (2026-12-22)


### Bug Fixes

* price the 5.6 and gpt-6.x models and name unpriced ones under flat_rate ([#615](https://github.com/lazynet/lazy-harness/issues/615)) ([42335b4](https://github.com/lazynet/lazy-harness/commit/42335b48cef2b2b2be0fbf03c39bc8bd66677fdf))


### Documentation

* fix 0.97.0 doc drift and record denylist evasions in backlog ([#613](https://github.com/lazynet/lazy-harness/issues/613)) ([3e06aaf](https://github.com/lazynet/lazy-harness/commit/3e06aafdb207a74655ff6b5f860d269d98b9b8cc))

## [0.97.0](https://github.com/lazynet/lazy-harness/compare/v0.96.1...v0.97.0) (2026-12-20)


### Features

* add lh run --unattended to deny permission prompts instead of waiting ([#612](https://github.com/lazynet/lazy-harness/issues/612)) ([b94d9ce](https://github.com/lazynet/lazy-harness/commit/b94d9ce19bf85a42a28a1d0c04fe13207c692a5e))
* guard skill inline shell and map new Claude Code hook events ([#610](https://github.com/lazynet/lazy-harness/issues/610)) ([2af8e9b](https://github.com/lazynet/lazy-harness/commit/2af8e9b527ff10711e9980e91e6473a000f3e060))
* scale the context gauge to the window the payload reports ([#609](https://github.com/lazynet/lazy-harness/issues/609)) ([0d24d46](https://github.com/lazynet/lazy-harness/commit/0d24d46bdc6052295dd5d035192bb1550c639a4a))


### Documentation

* record that /status diagnostics are not reachable headless in 2.1.353 ([#608](https://github.com/lazynet/lazy-harness/issues/608)) ([14f191a](https://github.com/lazynet/lazy-harness/commit/14f191a66ecac795936e2462349156e6563bfd41))

## [0.96.1](https://github.com/lazynet/lazy-harness/compare/v0.96.0...v0.96.1) (2026-12-10)


### Bug Fixes

* key memory by the session's project when its cwd drifts, and fix the status memory/profiles views ([#607](https://github.com/lazynet/lazy-harness/issues/607)) ([0b99fa7](https://github.com/lazynet/lazy-harness/commit/0b99fa73c3166ff166341abf81b50d8eeefa63f6))


### Documentation

* **backlog:** open the lh unit status shadow window ([83aa74b](https://github.com/lazynet/lazy-harness/commit/83aa74b6288a95f3d0da3ee1126e7b40c5dd7096))

## [0.96.0](https://github.com/lazynet/lazy-harness/compare/v0.95.1...v0.96.0) (2026-12-04)


### Features

* **units:** add lh unit status to measure orchestrated units ([#605](https://github.com/lazynet/lazy-harness/issues/605)) ([de044d1](https://github.com/lazynet/lazy-harness/commit/de044d1b1fbc1c001201474adfb1bb9d0f580407))


### Documentation

* document --base and the shipped receipt shape of lh unit status ([e177a43](https://github.com/lazynet/lazy-harness/commit/e177a4389432fa94f86e7dc736addee65a311af4))
* **specs:** design unit receipts and an unattended supervisor ([a56c161](https://github.com/lazynet/lazy-harness/commit/a56c16178b65ebb1f1db905694921550650c8169))
* **specs:** plan lh unit status stage 1 ([a183036](https://github.com/lazynet/lazy-harness/commit/a1830360e07bc516b5fa84d370bcb7e248552672))

## [0.95.1](https://github.com/lazynet/lazy-harness/compare/v0.95.0...v0.95.1) (2026-11-17)


### Documentation

* record that a hidden-only push cuts no release ([#602](https://github.com/lazynet/lazy-harness/issues/602)) ([fb86ec4](https://github.com/lazynet/lazy-harness/commit/fb86ec4cb56a7d8b6d1c682c4a9f6d972799dcc2))

## [0.95.0](https://github.com/lazynet/lazy-harness/compare/v0.94.0...v0.95.0) (2026-11-13)


### Features

* dedup learnings at persist time and record their agent and host ([#598](https://github.com/lazynet/lazy-harness/issues/598)) ([3e637f6](https://github.com/lazynet/lazy-harness/commit/3e637f6a221ac75bc0e9398563cf0e3701413fa6))


### Bug Fixes

* fold into a learning's Also seen section under a store lock ([#599](https://github.com/lazynet/lazy-harness/issues/599)) ([884fba4](https://github.com/lazynet/lazy-harness/commit/884fba4a79da360687ce9905c5428170e468113d))


### Documentation

* close coherence-audit drift found at 0.94.0 ([#595](https://github.com/lazynet/lazy-harness/issues/595)) ([a028c48](https://github.com/lazynet/lazy-harness/commit/a028c48eb9896bd2c7281e792488b2e85bad951d))

## [0.94.0](https://github.com/lazynet/lazy-harness/compare/v0.93.0...v0.94.0) (2026-11-07)


### Features

* repo instructions gate flags CLAUDE.local.md without an AGENTS.md import ([#593](https://github.com/lazynet/lazy-harness/issues/593)) ([0fedcf4](https://github.com/lazynet/lazy-harness/commit/0fedcf4eaf759b65a4a7d9d09d78ebdc8abe203f))


### Bug Fixes

* rightsize measures the worktree contract it runs from ([#592](https://github.com/lazynet/lazy-harness/issues/592)) ([6137d23](https://github.com/lazynet/lazy-harness/commit/6137d2371f28bf40515f49d974c3c49c833f3c20))


### Documentation

* close coherence-audit drift found at 0.93.0 ([#591](https://github.com/lazynet/lazy-harness/issues/591)) ([8a2aa4f](https://github.com/lazynet/lazy-harness/commit/8a2aa4f5b91208a337d63d9dd64f473d23e19672))

## [0.93.0](https://github.com/lazynet/lazy-harness/compare/v0.92.2...v0.93.0) (2026-11-07)


### Features

* dedupe reworded failures and expire stale proposals ([#589](https://github.com/lazynet/lazy-harness/issues/589)) ([2206491](https://github.com/lazynet/lazy-harness/commit/2206491abca279e46a464dfaf97fbb1efcce388e))


### Bug Fixes

* graph discovery skips scratch repos nested in temp or ignored dirs ([#587](https://github.com/lazynet/lazy-harness/issues/587)) ([89a4194](https://github.com/lazynet/lazy-harness/commit/89a4194b77dd7343bc0bfd7e211cb02d1069378b))
* repo instructions gate skips git-ignored CLAUDE.md files ([#586](https://github.com/lazynet/lazy-harness/issues/586)) ([dce342c](https://github.com/lazynet/lazy-harness/commit/dce342c64f60779df221f8a331ff4c86964682fc))


### Documentation

* compress AGENTS.md verification gates under the 12 KB ceiling ([#588](https://github.com/lazynet/lazy-harness/issues/588)) ([5fc35ff](https://github.com/lazynet/lazy-harness/commit/5fc35ff028d24e2ac18b5d2aaa6c4e9e20582615))

## [0.92.2](https://github.com/lazynet/lazy-harness/compare/v0.92.1...v0.92.2) (2026-11-06)


### Bug Fixes

* keep agent temp files in &lt;repo&gt;/.tmp ([#584](https://github.com/lazynet/lazy-harness/issues/584)) ([f302501](https://github.com/lazynet/lazy-harness/commit/f302501e28320ae1678aa571c2bacdce3c1084b2))

## [0.92.1](https://github.com/lazynet/lazy-harness/compare/v0.92.0...v0.92.1) (2026-11-02)


### Bug Fixes

* handoff-now queues the memory_dir the SessionEnd hook resolves ([#582](https://github.com/lazynet/lazy-harness/issues/582)) ([5f1168a](https://github.com/lazynet/lazy-harness/commit/5f1168abf2cd5c27ce55708f3a6026d9453a54d5))

## [0.92.0](https://github.com/lazynet/lazy-harness/compare/v0.91.1...v0.92.0) (2026-11-02)


### Features

* doctor reports evaluator contamination in the knowledge store ([#574](https://github.com/lazynet/lazy-harness/issues/574)) ([7e0c964](https://github.com/lazynet/lazy-harness/commit/7e0c9649219d21072385d1ee10cf0d0fcc37edd3))
* record evaluator inference spend in metrics.db ([#577](https://github.com/lazynet/lazy-harness/issues/577)) ([05e9a17](https://github.com/lazynet/lazy-harness/commit/05e9a17f2e640878b2111ef94cf585a978efc8ff))


### Bug Fixes

* evaluator runs claude -p without hooks or transcript ([#575](https://github.com/lazynet/lazy-harness/issues/575)) ([15c73f8](https://github.com/lazynet/lazy-harness/commit/15c73f8052380a94195e7f0ac0648b02a09f8ecf))
* inference rows are spend, not sessions; failed sink build keeps the local row ([#578](https://github.com/lazynet/lazy-harness/issues/578)) ([2780f0e](https://github.com/lazynet/lazy-harness/commit/2780f0efaffa84104a5a963dc141a2532bbf831b))
* lh exec --role records spend under the caller's workload and fills envelope tokens ([#579](https://github.com/lazynet/lazy-harness/issues/579)) ([ba00bec](https://github.com/lazynet/lazy-harness/commit/ba00bec33a1efc989c11ea7ac690260b7239effd))
* lh exec runs claude without settings hooks, keeping its tool guards ([#576](https://github.com/lazynet/lazy-harness/issues/576)) ([0c8b7b6](https://github.com/lazynet/lazy-harness/commit/0c8b7b610ff8ef3a0461b07e648c851f6f994743))
* session export skips evaluator sessions ([#573](https://github.com/lazynet/lazy-harness/issues/573)) ([96240bc](https://github.com/lazynet/lazy-harness/commit/96240bc66644a91921038426365295b4a3631a18))


### Refactors

* one headless isolation argv for claude -p ([#580](https://github.com/lazynet/lazy-harness/issues/580)) ([1d9dd79](https://github.com/lazynet/lazy-harness/commit/1d9dd7990b6955ebfdc7f18f1fe6eaeb9641bbb3))
* remove the compound-loop project_update path (ADR-072) ([#559](https://github.com/lazynet/lazy-harness/issues/559)) ([f833ff1](https://github.com/lazynet/lazy-harness/commit/f833ff15f37a7bfe86ef8f6bce53b54e6d25403e))


### Documentation

* close eight coherence-drift entries ([#567](https://github.com/lazynet/lazy-harness/issues/567)) ([a6570fc](https://github.com/lazynet/lazy-harness/commit/a6570fc7e04a181cbdfcea04bcc1792342f65305))
* close remaining coherence-drift entries ([#572](https://github.com/lazynet/lazy-harness/issues/572)) ([fa75458](https://github.com/lazynet/lazy-harness/commit/fa75458cbbde663ac636e73e2bad3b1b248b2080))
* close the 0.92.0 pre-release drift ([#581](https://github.com/lazynet/lazy-harness/issues/581)) ([16b0ba8](https://github.com/lazynet/lazy-harness/commit/16b0ba85f15c3dbd5aec11702186b58da87f7b87))
* design for completing the copilot adapter ([#501](https://github.com/lazynet/lazy-harness/issues/501)) ([8171dc5](https://github.com/lazynet/lazy-harness/commit/8171dc58f6686ff65030fc25c425321b46723fc6))
* record sensitive-var and release-PR-checks rules ([#570](https://github.com/lazynet/lazy-harness/issues/570)) ([eb6a5e1](https://github.com/lazynet/lazy-harness/commit/eb6a5e11743922f802ed09d2255a24a06d61f5c8))

## [0.91.1](https://github.com/lazynet/lazy-harness/compare/v0.91.0...v0.91.1) (2026-10-31)


### Bug Fixes

* evaluator sessions no longer clobber the handoff ([#568](https://github.com/lazynet/lazy-harness/issues/568)) ([7b48adb](https://github.com/lazynet/lazy-harness/commit/7b48adb6d780223b105b8fae37d80aee134eccd4))

## [0.91.0](https://github.com/lazynet/lazy-harness/compare/v0.90.0...v0.91.0) (2026-10-31)


### Features

* statusline shows only session identity ([#565](https://github.com/lazynet/lazy-harness/issues/565)) ([2b0fdc9](https://github.com/lazynet/lazy-harness/commit/2b0fdc910177bbeb3bb96e6ec0298a98ab09a228))

## [0.90.0](https://github.com/lazynet/lazy-harness/compare/v0.89.7...v0.90.0) (2026-10-28)


### Features

* scheduler status and doctor report each job's last exit status ([#562](https://github.com/lazynet/lazy-harness/issues/562)) ([e141c3c](https://github.com/lazynet/lazy-harness/commit/e141c3ce43c60dba3b10c8701118cf4442a5b2e4))


### Bug Fixes

* knowledge push merges instead of rebasing and resolves handoff conflicts newest-wins ([#561](https://github.com/lazynet/lazy-harness/issues/561)) ([4bed010](https://github.com/lazynet/lazy-harness/commit/4bed010fe4530ad37c3025581c9c25ad1577998d))


### Documentation

* describe the knowledge push cycle as fetch and merge ([dbc131c](https://github.com/lazynet/lazy-harness/commit/dbc131c651f08901ccc301e132f65baa7cec79d6))

## [0.89.7](https://github.com/lazynet/lazy-harness/compare/v0.89.6...v0.89.7) (2026-10-27)


### Bug Fixes

* engram-persist passes the title after --, logs both streams, and quarantines an entry that keeps failing ([#556](https://github.com/lazynet/lazy-harness/issues/556)) ([2740cd1](https://github.com/lazynet/lazy-harness/commit/2740cd1d5b42f731cc11e2403eacae32a74d24bd))
* prune missing prefixes when decoding project names so status memory finishes ([#555](https://github.com/lazynet/lazy-harness/issues/555)) ([4a49318](https://github.com/lazynet/lazy-harness/commit/4a493182afedacbb8b04b6b071e71a7f09caf30f))
* status cron reads a systemd timer's last run from the scheduler, not log files ([#558](https://github.com/lazynet/lazy-harness/issues/558)) ([f77b225](https://github.com/lazynet/lazy-harness/commit/f77b225c6f59a0c51fb19ca80356da6981b1e892))
* test isolation clears every adapter's config-dir variable, not only Claude's ([#551](https://github.com/lazynet/lazy-harness/issues/551)) ([9a4d094](https://github.com/lazynet/lazy-harness/commit/9a4d0945a24ab080d872e1fe009af9c211aa1eb2))


### Documentation

* add ADR criterion and backlog item for mechanical-check proposals ([#553](https://github.com/lazynet/lazy-harness/issues/553)) ([f7e422c](https://github.com/lazynet/lazy-harness/commit/f7e422cfe25ca80fe2bd469965b61f020447f0f5))
* add backlog items for launch ratio, codex-auto-review coverage and spurious memory rows ([0338245](https://github.com/lazynet/lazy-harness/commit/03382453ba6371cf3a8e1287a4274ab92a22f869))

## [0.89.6](https://github.com/lazynet/lazy-harness/compare/v0.89.5...v0.89.6) (2026-10-20)


### Bug Fixes

* doctor reads the default profile's engram metrics outside an agent session ([#548](https://github.com/lazynet/lazy-harness/issues/548)) ([1256aaf](https://github.com/lazynet/lazy-harness/commit/1256aafd228d283c50b531a73e33edfa5cf6cb8c))
* lh doctor fails on a graph error in a present repo, skips absent ones ([#547](https://github.com/lazynet/lazy-harness/issues/547)) ([4ba1ccc](https://github.com/lazynet/lazy-harness/commit/4ba1ccc25d9e9e44db064803994b8fd77e3a1098))


### Documentation

* say engram-persist logs live in the hook profile's runtime dir ([d2f2e43](https://github.com/lazynet/lazy-harness/commit/d2f2e43417bb971b29f177c30063118bde19f379))
* say scheduled jobs read credentials from the secrets file, not the job definition ([#549](https://github.com/lazynet/lazy-harness/issues/549)) ([ab8306d](https://github.com/lazynet/lazy-harness/commit/ab8306ded38e1fab1adbe6db77ad55f68dd95e61))

## [0.89.5](https://github.com/lazynet/lazy-harness/compare/v0.89.4...v0.89.5) (2026-10-12)


### Bug Fixes

* close the two low findings of the 0.89.4 coherence audit ([#545](https://github.com/lazynet/lazy-harness/issues/545)) ([3623261](https://github.com/lazynet/lazy-harness/commit/362326186cb9324b3a323478481cd1c556e2fb14))

## [0.89.4](https://github.com/lazynet/lazy-harness/compare/v0.89.3...v0.89.4) (2026-10-12)


### Bug Fixes

* deploy output no longer claims a ~/.claude symlink step ([#542](https://github.com/lazynet/lazy-harness/issues/542)) ([90e1bd8](https://github.com/lazynet/lazy-harness/commit/90e1bd8a63211402995e370d5bb079e9b7b7430b))
* keep pytest temp files outside any git checkout ([#541](https://github.com/lazynet/lazy-harness/issues/541)) ([f90a77a](https://github.com/lazynet/lazy-harness/commit/f90a77a865c8169d442d030b42e5ecdf33663463))


### Documentation

* close the architecture and how-page drift from the 0.89.3 coherence audit ([#540](https://github.com/lazynet/lazy-harness/issues/540)) ([c8b8254](https://github.com/lazynet/lazy-harness/commit/c8b8254eef5600981e25c15accc18cc2c0767291))
* close the reference drift from the 0.89.3 coherence audit ([#539](https://github.com/lazynet/lazy-harness/issues/539)) ([50300f6](https://github.com/lazynet/lazy-harness/commit/50300f626a49de0ebb96d512b7d87b57cb018c74))

## [0.89.3](https://github.com/lazynet/lazy-harness/compare/v0.89.2...v0.89.3) (2026-10-11)


### Bug Fixes

* give /coherence-audit its own drift ledger ([#535](https://github.com/lazynet/lazy-harness/issues/535)) ([b75a284](https://github.com/lazynet/lazy-harness/commit/b75a284249cbf6cbd0079d5a082f0e57a72532ee))


### Documentation

* annotate ADR drift found by the 0.89.2 coherence audit ([#536](https://github.com/lazynet/lazy-harness/issues/536)) ([845186c](https://github.com/lazynet/lazy-harness/commit/845186c18288efc894185a7d8ae097b786106d43))
* close the prose drift from the 0.89.2 coherence audit ([#537](https://github.com/lazynet/lazy-harness/issues/537)) ([0712db0](https://github.com/lazynet/lazy-harness/commit/0712db08bfa82aa4f41aec76a3e55ab99427ff19))

## [0.89.2](https://github.com/lazynet/lazy-harness/compare/v0.89.1...v0.89.2) (2026-10-10)


### Bug Fixes

* honour --memory-dir given on lh memory proposals held ([#533](https://github.com/lazynet/lazy-harness/issues/533)) ([3bc60b3](https://github.com/lazynet/lazy-harness/commit/3bc60b3614211516fd92cef8c26e049e910839cc))

## [0.89.1](https://github.com/lazynet/lazy-harness/compare/v0.89.0...v0.89.1) (2026-10-10)


### Bug Fixes

* drop discovered graph repos whose graph is gone ([#530](https://github.com/lazynet/lazy-harness/issues/530)) ([cb25164](https://github.com/lazynet/lazy-harness/commit/cb25164b2702ece67702284bdbc6d3d464ded82d))
* mark an unchanged graph fresh after lh knowledge graph update ([#527](https://github.com/lazynet/lazy-harness/issues/527)) ([094a9ac](https://github.com/lazynet/lazy-harness/commit/094a9ac5484f3e29814b98b7454c2ddcd3c67102))
* subtract requeued held proposals from the lh doctor count ([#529](https://github.com/lazynet/lazy-harness/issues/529)) ([1adfdc9](https://github.com/lazynet/lazy-harness/commit/1adfdc975cbae9a5a103fca9ba06d9e8c6c56a84))


### Documentation

* align held count, graph freshness and discovered scope with the code ([#531](https://github.com/lazynet/lazy-harness/issues/531)) ([5bb3db8](https://github.com/lazynet/lazy-harness/commit/5bb3db81b2c9f126fd0abf01956e129983677453))

## [0.89.0](https://github.com/lazynet/lazy-harness/compare/v0.88.0...v0.89.0) (2026-10-10)


### Features

* fail closed on a codex blocking hook that cannot start ([#525](https://github.com/lazynet/lazy-harness/issues/525)) ([736d4c2](https://github.com/lazynet/lazy-harness/commit/736d4c22938ba166efc064b04dd13a5c2d58bc41))

## [0.88.0](https://github.com/lazynet/lazy-harness/compare/v0.87.0...v0.88.0) (2026-10-09)


### Features

* deploy blocking hooks to claude code with onFailure block ([#521](https://github.com/lazynet/lazy-harness/issues/521)) ([935127b](https://github.com/lazynet/lazy-harness/commit/935127b1dc0ca9f20f65f3b80d96436b4b9b4bfd))
* keep session grades out of the PRJ and summarise them in lh doctor ([#524](https://github.com/lazynet/lazy-harness/issues/524)) ([f95f96e](https://github.com/lazynet/lazy-harness/commit/f95f96ee2567a58128b4ad35a6d721baa30b37df))


### Bug Fixes

* align agents.md gate command with tdd-check ([#523](https://github.com/lazynet/lazy-harness/issues/523)) ([1c0429f](https://github.com/lazynet/lazy-harness/commit/1c0429f617b6658ab1fa6bbbbc047424fdd90965))

## [0.87.0](https://github.com/lazynet/lazy-harness/compare/v0.86.1...v0.87.0) (2026-10-09)


### Features

* repair graph repos and refresh them after merges ([#517](https://github.com/lazynet/lazy-harness/issues/517)) ([2af6145](https://github.com/lazynet/lazy-harness/commit/2af61457e9fcf24f74629e4d008eccb869d57780))
* report graph repo health in lh doctor ([#520](https://github.com/lazynet/lazy-harness/issues/520)) ([b3920f3](https://github.com/lazynet/lazy-harness/commit/b3920f398cefa10f8a1b7000969c5678c970a23a))


### Bug Fixes

* measure graph freshness against the last code commit ([#516](https://github.com/lazynet/lazy-harness/issues/516)) ([04ed5c2](https://github.com/lazynet/lazy-harness/commit/04ed5c293f753f1d3a4330b4ae4caa8aa62fa480))
* pin every clock and the console width in two date- and width-dependent tests ([#519](https://github.com/lazynet/lazy-harness/issues/519)) ([5c70b34](https://github.com/lazynet/lazy-harness/commit/5c70b348ce56adb66a13ea271c7e313421339847))
* scope graph assist adoption denominator ([#518](https://github.com/lazynet/lazy-harness/issues/518)) ([020c02a](https://github.com/lazynet/lazy-harness/commit/020c02a370e6374b0e5bbe18af3f4649af2e31cd))
* skip attachment records when scanning for an interactive session marker ([#515](https://github.com/lazynet/lazy-harness/issues/515)) ([b22ed69](https://github.com/lazynet/lazy-harness/commit/b22ed694d087d78df63bbfeb8dd9ccd832460c18))


### Documentation

* **backlog:** record 2026-10-08 graphify and test-env readings ([dcc25ee](https://github.com/lazynet/lazy-harness/commit/dcc25ee655254ee2d67e033f952eb89d27cfa23f))
* **roadmap:** close ADR-061 receiver and panel rollout ([cbc86aa](https://github.com/lazynet/lazy-harness/commit/cbc86aa5f68ad4e0290ac082a8ade43167e5a4b2))
* **specs:** record the inject_goal_prompt kill ([52bb9c6](https://github.com/lazynet/lazy-harness/commit/52bb9c60c0828a504c8a4bd7d8f42df2d07e136d))

## [0.86.1](https://github.com/lazynet/lazy-harness/compare/v0.86.0...v0.86.1) (2026-10-08)


### Bug Fixes

* age undelivered outbox rows from their last requeue ([#512](https://github.com/lazynet/lazy-harness/issues/512)) ([664f785](https://github.com/lazynet/lazy-harness/commit/664f7854931ae39346615dfa5cbdfbf6b9f2000e))
* price gpt-6.1-sol ([#511](https://github.com/lazynet/lazy-harness/issues/511)) ([323b3c9](https://github.com/lazynet/lazy-harness/commit/323b3c9e8b7df29491ebb6c077a5707fef789b97))


### Documentation

* fix 2026-10-08 coherence-audit drift ([#510](https://github.com/lazynet/lazy-harness/issues/510)) ([a011aa8](https://github.com/lazynet/lazy-harness/commit/a011aa81acfb90652491ae2f75e74a885a75409d))

## [0.86.0](https://github.com/lazynet/lazy-harness/compare/v0.85.1...v0.86.0) (2026-10-08)


### Features

* price claude haiku 5.5 by prompt length ([#509](https://github.com/lazynet/lazy-harness/issues/509)) ([ef721e4](https://github.com/lazynet/lazy-harness/commit/ef721e4285e9fc6f0eb27d769726189e53ef5ffc))


### Documentation

* **backlog:** close codex session-end worker item ([306ae11](https://github.com/lazynet/lazy-harness/commit/306ae1157d8c7ada9d2b9b41fff8934abef45a9e))

## [0.85.1](https://github.com/lazynet/lazy-harness/compare/v0.85.0...v0.85.1) (2026-10-08)


### Bug Fixes

* spawn the session-end worker under the hook's profile ([#506](https://github.com/lazynet/lazy-harness/issues/506)) ([32ac7f8](https://github.com/lazynet/lazy-harness/commit/32ac7f891d5e26d2922e3925017d94e32e748951))

## [0.85.0](https://github.com/lazynet/lazy-harness/compare/v0.84.0...v0.85.0) (2026-10-06)


### Features

* keep agent temp files in the repository tmp dir ([#504](https://github.com/lazynet/lazy-harness/issues/504)) ([28ba5e9](https://github.com/lazynet/lazy-harness/commit/28ba5e9e6510cb998a2f3d8314f2f0b7c8e721dc))


### Documentation

* **backlog:** record contaminated kill-criterion B reading ([43e1718](https://github.com/lazynet/lazy-harness/commit/43e1718a94f4028aa734843c77cc4ed13e939c02))
* **specs:** design contract-aware compound-loop evaluator ([60eb943](https://github.com/lazynet/lazy-harness/commit/60eb9431fb63bfb5d6457f639996f7af92191c84))

## [0.84.0](https://github.com/lazynet/lazy-harness/compare/v0.83.5...v0.84.0) (2026-10-05)


### Features

* support Engram 3.0.0 ([#502](https://github.com/lazynet/lazy-harness/issues/502)) ([d8fac88](https://github.com/lazynet/lazy-harness/commit/d8fac88d3316b3b9ec686041a2bc12c7f165d4a0))


### Documentation

* record external hook placement in ADR-042 ([#499](https://github.com/lazynet/lazy-harness/issues/499)) ([ce5b19f](https://github.com/lazynet/lazy-harness/commit/ce5b19fa8e540110dbd3493f8a8dc5a33d53280b))

## [0.83.5](https://github.com/lazynet/lazy-harness/compare/v0.83.4...v0.83.5) (2026-10-01)


### Bug Fixes

* keep foreign hook shape that moshi-hook doctor checks ([#497](https://github.com/lazynet/lazy-harness/issues/497)) ([38bd51b](https://github.com/lazynet/lazy-harness/commit/38bd51bbe22c1310e988b5518995dce2c57a3ae7))

## [0.83.4](https://github.com/lazynet/lazy-harness/compare/v0.83.3...v0.83.4) (2026-09-30)


### Bug Fixes

* report broken profile skill symlinks on deploy ([#495](https://github.com/lazynet/lazy-harness/issues/495)) ([b10024e](https://github.com/lazynet/lazy-harness/commit/b10024e38d7e6148d5130ac797fa4aa5ebbad80d))

## [0.83.3](https://github.com/lazynet/lazy-harness/compare/v0.83.2...v0.83.3) (2026-09-30)


### Bug Fixes

* judge handoff staleness from the author's transcript across agents ([#493](https://github.com/lazynet/lazy-harness/issues/493)) ([4e9f577](https://github.com/lazynet/lazy-harness/commit/4e9f577c81b1a92cb0c572a38a323b588b326a5f))
* keep generated .envrc paths literal to the shell ([#492](https://github.com/lazynet/lazy-harness/issues/492)) ([b8292e6](https://github.com/lazynet/lazy-harness/commit/b8292e68d445ded29362edd57766a740dd742dac))
* stop the PreToolUse guards reading quoted text as commands ([#491](https://github.com/lazynet/lazy-harness/issues/491)) ([596e79a](https://github.com/lazynet/lazy-harness/commit/596e79a70444642f0e42a29d994cc4d07ad1d8e5))


### Documentation

* fix drift found by the pre-release coherence audit ([6d080e6](https://github.com/lazynet/lazy-harness/commit/6d080e6992252f6dc2a22613561ce98822342ee7))
* record iteration 1 closures and handoff findings in the backlog ([1a7aff1](https://github.com/lazynet/lazy-harness/commit/1a7aff14735d1c9f287d58fc8a3a910a3c9cd37b))
* specify eval pilot and stabilize graph index test ([#489](https://github.com/lazynet/lazy-harness/issues/489)) ([03db752](https://github.com/lazynet/lazy-harness/commit/03db75263c2a8ae3e55112938311a3619059312f))

## [0.83.2](https://github.com/lazynet/lazy-harness/compare/v0.83.1...v0.83.2) (2026-09-29)


### Bug Fixes

* stop the compound loop paying for work it cannot use ([#486](https://github.com/lazynet/lazy-harness/issues/486)) ([b510ed2](https://github.com/lazynet/lazy-harness/commit/b510ed226d683e8fd71f26d940af8551fcee5e83))


### Documentation

* ADR-069 agent config is tested by an eval suite ([#487](https://github.com/lazynet/lazy-harness/issues/487)) ([7d96b67](https://github.com/lazynet/lazy-harness/commit/7d96b67a88cf1e64db198239fbd0211f9cb00aa3))

## [0.83.1](https://github.com/lazynet/lazy-harness/compare/v0.83.0...v0.83.1) (2026-09-29)


### Bug Fixes

* price claude-sonnet-5-5 ([eb19096](https://github.com/lazynet/lazy-harness/commit/eb19096c4c8ee80dca36603ec3823ee9cb15489c))

## [0.83.0](https://github.com/lazynet/lazy-harness/compare/v0.82.3...v0.83.0) (2026-09-26)


### Features

* always load graphify MCP tools in Claude Code ([#482](https://github.com/lazynet/lazy-harness/issues/482)) ([c3c8e69](https://github.com/lazynet/lazy-harness/commit/c3c8e69142b34eefa8fde3fbfa21db07c70c7e1d))

## [0.82.3](https://github.com/lazynet/lazy-harness/compare/v0.82.2...v0.82.3) (2026-09-26)


### Documentation

* sweep stale allow_patterns workarounds and the git-options comment ([#480](https://github.com/lazynet/lazy-harness/issues/480)) ([8de0bf3](https://github.com/lazynet/lazy-harness/commit/8de0bf339dddec325931ae5a8824905b9d76a3d7))

## [0.82.2](https://github.com/lazynet/lazy-harness/compare/v0.82.1...v0.82.2) (2026-09-26)


### Bug Fixes

* close git abbreviation and unknown-option bypasses in the security guard ([#477](https://github.com/lazynet/lazy-harness/issues/477)) ([ad6d8cc](https://github.com/lazynet/lazy-harness/commit/ad6d8cc3091e4d521095f97a68ee0bfe702020bf))


### Documentation

* fix post-0.82 spec drift and reorder the backlog attack plan ([#478](https://github.com/lazynet/lazy-harness/issues/478)) ([7854e49](https://github.com/lazynet/lazy-harness/commit/7854e49ffc21d0665117f11daf84b5415042322c))

## [0.82.1](https://github.com/lazynet/lazy-harness/compare/v0.82.0...v0.82.1) (2026-09-25)


### Bug Fixes

* declare PyYAML as runtime dependency ([#475](https://github.com/lazynet/lazy-harness/issues/475)) ([f84d6d0](https://github.com/lazynet/lazy-harness/commit/f84d6d040ff03a78b291fca138b934cd69ccddc3))

## [0.82.0](https://github.com/lazynet/lazy-harness/compare/v0.81.1...v0.82.0) (2026-09-25)


### Features

* integrate harness review improvements ([#473](https://github.com/lazynet/lazy-harness/issues/473)) ([ca935eb](https://github.com/lazynet/lazy-harness/commit/ca935eb4e5b33670d1819ec1e2d4547e1547e04c))

## [0.81.1](https://github.com/lazynet/lazy-harness/compare/v0.81.0...v0.81.1) (2026-09-25)


### Bug Fixes

* read the context window through the profile's transcript reader ([#471](https://github.com/lazynet/lazy-harness/issues/471)) ([94be6b3](https://github.com/lazynet/lazy-harness/commit/94be6b3f3b210195d5d89c114709febb9132f1a3))

## [0.81.0](https://github.com/lazynet/lazy-harness/compare/v0.80.0...v0.81.0) (2026-09-25)


### Features

* answer code-symbol searches from the graph in Claude Code ([#469](https://github.com/lazynet/lazy-harness/issues/469)) ([de89535](https://github.com/lazynet/lazy-harness/commit/de8953513ef970b52ac4f7c9862db838623afe2c))
* pin graphify 0.9.67 after probing every surface lh depends on ([e56826e](https://github.com/lazynet/lazy-harness/commit/e56826ea79285ded3b8c75b8ea591007a4da3054))


### Bug Fixes

* resolve agent-scoped builtins in the shared merge and close the 0.81.0 audit drift ([#470](https://github.com/lazynet/lazy-harness/issues/470)) ([aa1c5b6](https://github.com/lazynet/lazy-harness/commit/aa1c5b6ed0c094631a71d35ba2488d79eabc9c41))


### Documentation

* design graph assist for Claude Code graphify adoption ([90b3eb0](https://github.com/lazynet/lazy-harness/commit/90b3eb08de972b9d496ac829bec41400edd1b38d))
* record the Mac engram 2.1.0 migration and the plugin-update gotcha ([66ef1dd](https://github.com/lazynet/lazy-harness/commit/66ef1ddc5e8ce607c79e2115cf08a2e023d5efdb))
* record the silent knowledge-push failure, the launchd probe and graphify adoption ([1613906](https://github.com/lazynet/lazy-harness/commit/161390660f6d361afd3f49bae30121419c0fe7b4))

## [0.80.0](https://github.com/lazynet/lazy-harness/compare/v0.79.1...v0.80.0) (2026-09-24)


### Features

* pin engram 2.1.0 and match its MCP entry to the 2.x ownership check ([375fc95](https://github.com/lazynet/lazy-harness/commit/375fc9558001e56f6560bbfc554bb6c768b2a2cf))


### Bug Fixes

* resolve media backlog session and memory issues ([#463](https://github.com/lazynet/lazy-harness/issues/463)) ([f1b2dd4](https://github.com/lazynet/lazy-harness/commit/f1b2dd41f8fe87011d2516af36bdc17ac3c7151e))


### Documentation

* close the 0.80.0 coherence-audit drift (8 findings) ([#466](https://github.com/lazynet/lazy-harness/issues/466)) ([ccfe3af](https://github.com/lazynet/lazy-harness/commit/ccfe3af1f5e44011abf7e46abe83110de9f6ce7b))
* close the ALTA and three MEDIA entries after [#462](https://github.com/lazynet/lazy-harness/issues/462)-[#464](https://github.com/lazynet/lazy-harness/issues/464), record the follow-ups ([17a8249](https://github.com/lazynet/lazy-harness/commit/17a8249c41168bab261fc108f5dbe00a8c0dfa72))

## [0.79.1](https://github.com/lazynet/lazy-harness/compare/v0.79.0...v0.79.1) (2026-09-24)


### Bug Fixes

* backlog iterations 1-3 — hook fallback, metrics dry-run, memory integrity, agent-neutral paths ([#460](https://github.com/lazynet/lazy-harness/issues/460)) ([1c6dd8c](https://github.com/lazynet/lazy-harness/commit/1c6dd8c6d9412373c27bfca2f2e0629d42b0cf0d))


### Documentation

* close the 0.79.1 coherence-audit drift (13 findings) ([#461](https://github.com/lazynet/lazy-harness/issues/461)) ([d431830](https://github.com/lazynet/lazy-harness/commit/d4318308f5c01fc6d53d0cba6a93a6fb1d85cc11))
* close the iteration 1-3 backlog entries after [#460](https://github.com/lazynet/lazy-harness/issues/460) ([06c60c5](https://github.com/lazynet/lazy-harness/commit/06c60c5e70f4502b6004aa827b3241c9584378ba))
* record the ADR-068 fleet cutover and its findings in the backlog ([58d3ef5](https://github.com/lazynet/lazy-harness/commit/58d3ef5a9c838667a5d5783ff2ce7669e5def966))
* record the attack order for the next three iterations in the backlog ([82bf5aa](https://github.com/lazynet/lazy-harness/commit/82bf5aa6a539e9aa7768a6beffa9aea514f82d61))
* record the iteration branches and their findings in the backlog ([a2cad93](https://github.com/lazynet/lazy-harness/commit/a2cad932acb39fa260f680ccf848183e330d730c))

## [0.79.0](https://github.com/lazynet/lazy-harness/compare/v0.78.0...v0.79.0) (2026-09-23)


### Features

* profiles are identity × agent (ADR-068) ([#457](https://github.com/lazynet/lazy-harness/issues/457)) ([753679e](https://github.com/lazynet/lazy-harness/commit/753679e4fef49242f44dff5809af771d79c38cc9))


### Documentation

* close the 0.79.0 coherence audit drift ([#458](https://github.com/lazynet/lazy-harness/issues/458)) ([f4e45a5](https://github.com/lazynet/lazy-harness/commit/f4e45a568abc54f6bb64108d5632064b3f7af57f))
* record the engram-persist per-profile cursor finding ([21d6904](https://github.com/lazynet/lazy-harness/commit/21d690421e0a9cdfb79efd1407b1c8513fd92042))

## [0.78.0](https://github.com/lazynet/lazy-harness/compare/v0.77.0...v0.78.0) (2026-09-23)


### Features

* fail lh doctor on a deployed settings.json Claude Code would discard ([#454](https://github.com/lazynet/lazy-harness/issues/454)) ([b954d13](https://github.com/lazynet/lazy-harness/commit/b954d1381b821f72e4aaeadc2d58c9a4e9473ffc))
* report halted proposal queues across every project in lh doctor ([#450](https://github.com/lazynet/lazy-harness/issues/450)) ([2457160](https://github.com/lazynet/lazy-harness/commit/24571601723359549072f08e0ccbea95a9caddd1))


### Bug Fixes

* check each profile against the files its own agent loads ([#446](https://github.com/lazynet/lazy-harness/issues/446)) ([4dc737c](https://github.com/lazynet/lazy-harness/commit/4dc737c6762199c4b254640b7e2b72dfb601fd22))
* parse Claude Code pre-compact transcripts ([#451](https://github.com/lazynet/lazy-harness/issues/451)) ([971267e](https://github.com/lazynet/lazy-harness/commit/971267e830789f5d1d19317889e51ccd20f4bfe9))
* repair and report plugin paths left on the removed ~/.claude link ([#447](https://github.com/lazynet/lazy-harness/issues/447)) ([c7a9b6b](https://github.com/lazynet/lazy-harness/commit/c7a9b6b2bc607dcd5c0a2463f2b72b3ead2a946e))
* report displaced skill root entries ([#449](https://github.com/lazynet/lazy-harness/issues/449)) ([8a24a28](https://github.com/lazynet/lazy-harness/commit/8a24a282883713ec5a5e629b51cf39dce2f75c6b))
* resolve LLM API keys from owner-only secrets file ([#453](https://github.com/lazynet/lazy-harness/issues/453)) ([ed97008](https://github.com/lazynet/lazy-harness/commit/ed97008bb7694c81ee38632ed3661c5fc8625215))


### Documentation

* correct Codex MCP ADR and exclude Markdown from Ruff ([#452](https://github.com/lazynet/lazy-harness/issues/452)) ([8b3518f](https://github.com/lazynet/lazy-harness/commit/8b3518fd94de978bfd7fe9fe10bd9125dcb19dd9))
* record the 0.78.0 lanes and audit in the backlog ([#455](https://github.com/lazynet/lazy-harness/issues/455)) ([5ebaac4](https://github.com/lazynet/lazy-harness/commit/5ebaac41793124e971e054902c1ca44a4a34c8df))

## [0.77.0](https://github.com/lazynet/lazy-harness/compare/v0.76.11...v0.77.0) (2026-09-23)


### Features

* gate the repo fleet, flag a home CLAUDE.md, and measure AGENTS.md contracts ([#444](https://github.com/lazynet/lazy-harness/issues/444)) ([5607a79](https://github.com/lazynet/lazy-harness/commit/5607a79f43fb35c4e71315052a257e5075d25b05))


### Bug Fixes

* stop linking ~/.claude, which hid every repo AGENTS.md from Claude Code ([#442](https://github.com/lazynet/lazy-harness/issues/442)) ([f0355f0](https://github.com/lazynet/lazy-harness/commit/f0355f0949feb53fefebf07c0b95211d94e5ecd3))


### Documentation

* fix the 0.77.0 coherence-audit findings ([#445](https://github.com/lazynet/lazy-harness/issues/445)) ([70af255](https://github.com/lazynet/lazy-harness/commit/70af2556450e67d7a76786311a8342d0afdb9b5c))

## [0.76.11](https://github.com/lazynet/lazy-harness/compare/v0.76.10...v0.76.11) (2026-09-22)


### Bug Fixes

* price claude-opus-5-5, gpt-6-sol and gpt-5.6-luna ([#439](https://github.com/lazynet/lazy-harness/issues/439)) ([ce8c74f](https://github.com/lazynet/lazy-harness/commit/ce8c74f29dccee389246e4908e25ddb0d02a40f5))
* price gpt-6-luna ([#441](https://github.com/lazynet/lazy-harness/issues/441)) ([34b37d2](https://github.com/lazynet/lazy-harness/commit/34b37d2f62dd81c5b19464e62b2ae73080af02e9))


### Documentation

* **backlog:** close the displaced-symlink item against the CT rollout ([053b46d](https://github.com/lazynet/lazy-harness/commit/053b46d31fb09c186c1ce59010e085750a3d00d8))

## [0.76.10](https://github.com/lazynet/lazy-harness/compare/v0.76.9...v0.76.10) (2026-09-22)


### Bug Fixes

* carry a displaced config target into the deploy merge ([#437](https://github.com/lazynet/lazy-harness/issues/437)) ([e69d99d](https://github.com/lazynet/lazy-harness/commit/e69d99d7e9a40a8eea95d964a0237df25d4d259b))


### Documentation

* **backlog:** record lh deploy silently removing moshi's hooks ([9bc6cb2](https://github.com/lazynet/lazy-harness/commit/9bc6cb25c0fc63707f49e5cd64ab59db84f2d316))

## [0.76.9](https://github.com/lazynet/lazy-harness/compare/v0.76.8...v0.76.9) (2026-09-22)


### Bug Fixes

* widen the OpenAI rate windows to their published effective dates ([#434](https://github.com/lazynet/lazy-harness/issues/434)) ([1009501](https://github.com/lazynet/lazy-harness/commit/1009501d0e1e5a2e96e41d8f034b82dba436dc56))

## [0.76.8](https://github.com/lazynet/lazy-harness/compare/v0.76.7...v0.76.8) (2026-09-22)


### Bug Fixes

* derive the OpenAI context class from the prompt size ([#432](https://github.com/lazynet/lazy-harness/issues/432)) ([9c1cf9d](https://github.com/lazynet/lazy-harness/commit/9c1cf9d3a8795c1f959de05b513d8c81792c90c6))

## [0.76.7](https://github.com/lazynet/lazy-harness/compare/v0.76.6...v0.76.7) (2026-09-22)


### Bug Fixes

* subtract Codex's cached half from the charged input ([#430](https://github.com/lazynet/lazy-harness/issues/430)) ([1f24285](https://github.com/lazynet/lazy-harness/commit/1f2428598dd33f299589a6b984b877e738f646e4))

## [0.76.6](https://github.com/lazynet/lazy-harness/compare/v0.76.5...v0.76.6) (2026-09-22)


### Bug Fixes

* price Anthropic responses in the API-equivalent path ([#429](https://github.com/lazynet/lazy-harness/issues/429)) ([2ad8264](https://github.com/lazynet/lazy-harness/commit/2ad82647e4af06ddd69041f8cdce47fe07d596c8))


### Documentation

* prune reports/ and declare its retention policy ([#425](https://github.com/lazynet/lazy-harness/issues/425)) ([63fdaf9](https://github.com/lazynet/lazy-harness/commit/63fdaf9de6628189b29c4dea1ac3ca4ce3199c6f))
* record the settings.json incident as ADR-063, ADR-064 and one gate ([#427](https://github.com/lazynet/lazy-harness/issues/427)) ([b3d41ec](https://github.com/lazynet/lazy-harness/commit/b3d41ec8614fa0e003082ad3a2170c01c2eda71a))
* refresh the backlog against the tree at 0.76.5 ([#426](https://github.com/lazynet/lazy-harness/issues/426)) ([bf99d8e](https://github.com/lazynet/lazy-harness/commit/bf99d8e62205f5c37eab35bd518989890eb6abd3))

## [0.76.5](https://github.com/lazynet/lazy-harness/compare/v0.76.4...v0.76.5) (2026-09-21)


### Bug Fixes

* claim hook ownership by identity instead of ledger position ([#423](https://github.com/lazynet/lazy-harness/issues/423)) ([9d4cfed](https://github.com/lazynet/lazy-harness/commit/9d4cfed856ada8a2aacdfd270ff1a36eefd5e7b9))
* refuse settings.json writes shaped fatal to claude code ([#422](https://github.com/lazynet/lazy-harness/issues/422)) ([cd583dc](https://github.com/lazynet/lazy-harness/commit/cd583dc5f4e8d2b37fe804494ff6a78580de6e83))

## [0.76.4](https://github.com/lazynet/lazy-harness/compare/v0.76.3...v0.76.4) (2026-09-20)


### Bug Fixes

* move lh_hook_ownership ledger to a sidecar file ([#421](https://github.com/lazynet/lazy-harness/issues/421)) ([139ca77](https://github.com/lazynet/lazy-harness/commit/139ca776f91961ac4fd79bb0a480ddaa46cb9a69))


### Documentation

* close wave 1 rollout ([#419](https://github.com/lazynet/lazy-harness/issues/419)) ([f7bd530](https://github.com/lazynet/lazy-harness/commit/f7bd530556f4aa7509d8f79fb98d7a9362f287e0))

## [0.76.3](https://github.com/lazynet/lazy-harness/compare/v0.76.2...v0.76.3) (2026-09-20)


### Bug Fixes

* preserve unicode in claude config ([#417](https://github.com/lazynet/lazy-harness/issues/417)) ([2a337f6](https://github.com/lazynet/lazy-harness/commit/2a337f661d4e083ea1008e62acad1e53adb9f196))

## [0.76.2](https://github.com/lazynet/lazy-harness/compare/v0.76.1...v0.76.2) (2026-09-20)


### Bug Fixes

* preserve indirect profile skill links ([#415](https://github.com/lazynet/lazy-harness/issues/415)) ([df3148a](https://github.com/lazynet/lazy-harness/commit/df3148a5ee91140f61085c2a642fdca93b6ca027))

## [0.76.1](https://github.com/lazynet/lazy-harness/compare/v0.76.0...v0.76.1) (2026-09-20)


### Bug Fixes

* harden wave 1 rollout paths ([#413](https://github.com/lazynet/lazy-harness/issues/413)) ([3884064](https://github.com/lazynet/lazy-harness/commit/38840644227bb78a388ce363536e0645a91f2387))

## [0.76.0](https://github.com/lazynet/lazy-harness/compare/v0.75.0...v0.76.0) (2026-09-20)


### Features

* preserve externally owned hooks ([#412](https://github.com/lazynet/lazy-harness/issues/412)) ([bf96597](https://github.com/lazynet/lazy-harness/commit/bf965971c6a148eeb1dc28288111649be6012aff))


### Documentation

* document the multi-agent surface and fix the Claude-only front door ([#410](https://github.com/lazynet/lazy-harness/issues/410)) ([76edfed](https://github.com/lazynet/lazy-harness/commit/76edfedc48b1c78d1810100ad8fdb319a0a86657))

## [0.75.0](https://github.com/lazynet/lazy-harness/compare/v0.74.1...v0.75.0) (2026-09-19)


### Features

* implement wave 1 portable skills, instructions, costs and project state ([57222b4](https://github.com/lazynet/lazy-harness/commit/57222b42ebc64fae4e3973a1a59be613503bde83))


### Documentation

* **reports:** harness audit at 0.74.1 ([301ed7b](https://github.com/lazynet/lazy-harness/commit/301ed7beb5042f583b6d284ee223d7965cb4d71c))

## [0.74.1](https://github.com/lazynet/lazy-harness/compare/v0.74.0...v0.74.1) (2026-09-19)


### Documentation

* resolve profile coherence review ([#406](https://github.com/lazynet/lazy-harness/issues/406)) ([80a8632](https://github.com/lazynet/lazy-harness/commit/80a8632999cd0a17a2c75e86d64e3513283738fb))

## [0.74.0](https://github.com/lazynet/lazy-harness/compare/v0.73.0...v0.74.0) (2026-09-19)


### Features

* retire the legacy segment fallback; lh deploy assembles system docs ([#403](https://github.com/lazynet/lazy-harness/issues/403)) ([cc8d545](https://github.com/lazynet/lazy-harness/commit/cc8d545e79b8d8bf1c11999bd371160ec45f9475))


### Documentation

* align release 0.74 governance ([#405](https://github.com/lazynet/lazy-harness/issues/405)) ([5323d9a](https://github.com/lazynet/lazy-harness/commit/5323d9a4e76f76c5342825b38799b59a73d5b159))
* **backlog:** audit header, 3.14 heading, release-please CI startup failure ([#401](https://github.com/lazynet/lazy-harness/issues/401)) ([ffe607a](https://github.com/lazynet/lazy-harness/commit/ffe607aa616c659e5c10ac2ec8c5e0295370e591))

## [0.73.0](https://github.com/lazynet/lazy-harness/compare/v0.72.1...v0.73.0) (2026-09-18)


### Features

* lh doctor and lh deploy name MCP servers a profile's adapter cannot place ([#400](https://github.com/lazynet/lazy-harness/issues/400)) ([60c351d](https://github.com/lazynet/lazy-harness/commit/60c351d9a8ce9751208e0187e361fffa3bc0b14a))


### Documentation

* hooks page links ADR-048 by repository URL ([#397](https://github.com/lazynet/lazy-harness/issues/397)) ([b8b2a12](https://github.com/lazynet/lazy-harness/commit/b8b2a12a3999d2a792e273f96bb736bb664fe164))
* trust-hash measurement recorded, residuals tracked in the roadmap, H2 in the ledger ([#399](https://github.com/lazynet/lazy-harness/issues/399)) ([3879f81](https://github.com/lazynet/lazy-harness/commit/3879f81b0e7709efdb6e6359746037f73b9a8569))

## [0.72.1](https://github.com/lazynet/lazy-harness/compare/v0.72.0...v0.72.1) (2026-09-18)


### Bug Fixes

* F7 keeps its intentional word-split and is shellcheck-clean ([#395](https://github.com/lazynet/lazy-harness/issues/395)) ([299638e](https://github.com/lazynet/lazy-harness/commit/299638ee1a58f6234213b43069b3a39167bc31f3))
* F8 expected sets name only builtins the registry returns ([#390](https://github.com/lazynet/lazy-harness/issues/390)) ([2136e6e](https://github.com/lazynet/lazy-harness/commit/2136e6ec85c4c9df5294d486c3b3c986bc1cb890))


### Documentation

* **backlog:** [#390](https://github.com/lazynet/lazy-harness/issues/390) in §Done, env-leak test failures in §Open ([85b8516](https://github.com/lazynet/lazy-harness/commit/85b8516f6a30a8669e6672e2ae97bb106b32c619))
* **backlog:** four Codex lanes in §Done, two §Open entries closed ([546b1f4](https://github.com/lazynet/lazy-harness/commit/546b1f4b763ffd28f01e2c69005e125cd63f8c5d))

## [0.72.0](https://github.com/lazynet/lazy-harness/compare/v0.71.1...v0.72.0) (2026-09-18)


### Features

* flat-rate billing documented and tested end to end, exec cost_source speaks the v3 vocabulary ([#378](https://github.com/lazynet/lazy-harness/issues/378)) ([859a183](https://github.com/lazynet/lazy-harness/commit/859a1837eb3bc4d662f17d6808626092b2c0d00b))
* shared roots keep every agent's export, doctor speaks JSON, init knows agent and billing model (ADR-054) ([#380](https://github.com/lazynet/lazy-harness/issues/380)) ([9d3e148](https://github.com/lazynet/lazy-harness/commit/9d3e148db597bbb1005fd20272174a8d7710334c))
* system-doc segments by role, a Codex agent segment, and migrate renames them (ADR-055) ([#375](https://github.com/lazynet/lazy-harness/issues/375)) ([0d99dfb](https://github.com/lazynet/lazy-harness/commit/0d99dfbd10ec7e0a14a53694e0edfcc6922a79d2))


### Bug Fixes

* Codex hook groups carry matchers Codex can match, and F9 tells a silent hook from an allowing one (ADR-056) ([#382](https://github.com/lazynet/lazy-harness/issues/382)) ([b971a9b](https://github.com/lazynet/lazy-harness/commit/b971a9ba1f4d9090769a84debab01a19fb451921))
* Codex trust keys use the native event name, and the F9 gate observes what it asserts ([#376](https://github.com/lazynet/lazy-harness/issues/376)) ([8b785c7](https://github.com/lazynet/lazy-harness/commit/8b785c73d5ad87ca7faad11caaea58d33cfb58c1))
* recursion alone blocks, and F9 phase B judges Codex against the guard's contract (ADR-056) ([#385](https://github.com/lazynet/lazy-harness/issues/385)) ([d5caeb8](https://github.com/lazynet/lazy-harness/commit/d5caeb825b36cbac742c819fca6b4e1953c4635b))
* run-installed.sh avoids associative arrays for bash 3.2 ([#381](https://github.com/lazynet/lazy-harness/issues/381)) ([65bc51a](https://github.com/lazynet/lazy-harness/commit/65bc51af169d7a742915b602e27f3fc82ca43289))
* shellcheck runs on every gate script, copilot probe 1 is clean ([#389](https://github.com/lazynet/lazy-harness/issues/389)) ([c08089f](https://github.com/lazynet/lazy-harness/commit/c08089ff0277ae64f7f0c7c343ba40615f039c69))
* the F9 gate reads the command a block leaves behind, and the multi-agent designs close (ADR-056) ([#387](https://github.com/lazynet/lazy-harness/issues/387)) ([b29d8b8](https://github.com/lazynet/lazy-harness/commit/b29d8b8c68ff86e9dd7c13b01fe2db984485325a))
* the hook-exec probe reads what it wrote, ADR-056 records the measured matcher semantics, and probe 6 is designed ([#383](https://github.com/lazynet/lazy-harness/issues/383)) ([df93a9e](https://github.com/lazynet/lazy-harness/commit/df93a9e99c18bfd827345cfebc773b2c51980414))


### Documentation

* backlog records every PR merged since 0.71.1 ([#386](https://github.com/lazynet/lazy-harness/issues/386)) ([1b4ef75](https://github.com/lazynet/lazy-harness/commit/1b4ef7532ebf8fed2ca0bfd75a0747773f51cdf0))
* coherence audit before 0.72.0 closes 22 drift findings ([#388](https://github.com/lazynet/lazy-harness/issues/388)) ([89c825b](https://github.com/lazynet/lazy-harness/commit/89c825b01db967e723845b196577380cc8cf7e29))
* replace synthetic cost-reporting worked example with measured renders ([#384](https://github.com/lazynet/lazy-harness/issues/384)) ([c065c49](https://github.com/lazynet/lazy-harness/commit/c065c494c296949a2a031b006905dfcec69f51cd))

## [0.71.1](https://github.com/lazynet/lazy-harness/compare/v0.71.0...v0.71.1) (2026-09-17)


### Bug Fixes

* a stray executable in the version dir no longer hijacks the Claude launcher ([#374](https://github.com/lazynet/lazy-harness/issues/374)) ([b0bde54](https://github.com/lazynet/lazy-harness/commit/b0bde54de2002282e18a2c4b77dfc8b380276d54))
* F9 preflight follows the installed lh symlink to find the interpreter that imports lazy_harness ([#371](https://github.com/lazynet/lazy-harness/issues/371)) ([871504a](https://github.com/lazynet/lazy-harness/commit/871504a7a5885c36a3cfb8a328ca062cf205c00a))
* lh metrics ingest survives a foreign JSONL under a profile's sessions tree ([#373](https://github.com/lazynet/lazy-harness/issues/373)) ([02897cb](https://github.com/lazynet/lazy-harness/commit/02897cb3f295ffc9583675e74d168ee05e998e65))

## [0.71.0](https://github.com/lazynet/lazy-harness/compare/v0.70.0...v0.71.0) (2026-09-17)


### Features

* ingest resolves sessions through the adapter; Codex stays unmetered by measurement (ADR-051) ([#361](https://github.com/lazynet/lazy-harness/issues/361)) ([8e58510](https://github.com/lazynet/lazy-harness/commit/8e58510541e194da862c55367ba083cedcc05ebc))
* lh deploy prints the re-trust instruction when a Codex hook declaration changes; trust stale in doctor ([#367](https://github.com/lazynet/lazy-harness/issues/367)) ([5f088b3](https://github.com/lazynet/lazy-harness/commit/5f088b37bb17c872516445e896baa1f5ccebec27))
* lh metrics launches, doctor adoption line, and the fixed-horizon kill check (blast-radius decision 1) ([#360](https://github.com/lazynet/lazy-harness/issues/360)) ([037047e](https://github.com/lazynet/lazy-harness/commit/037047ec5d9614a00c9cc28de91163ee91342ed5))
* MetricEvent v3 — agent dimension and a billing model that admits flat rates (ADR-050) ([#364](https://github.com/lazynet/lazy-harness/issues/364)) ([0ae230a](https://github.com/lazynet/lazy-harness/commit/0ae230ac672f73f8d1b1f125342164ce3919a044))
* permission bypass as a declared intent — Bypass levels per adapter, lh run --bypass (ADR-049) ([#363](https://github.com/lazynet/lazy-harness/issues/363)) ([ce86cb3](https://github.com/lazynet/lazy-harness/commit/ce86cb3b3943e7b2d3f34635fae8cf64ed4c4f79))
* profile assets deploy per agent — shared and agent segments, file-level links, ownership ledger, lh profile migrate (ADR-052) ([#369](https://github.com/lazynet/lazy-harness/issues/369)) ([164b0f0](https://github.com/lazynet/lazy-harness/commit/164b0f062938f33d52e6bca3296a02b718891add))
* the sync hook is post-tool-use-sync-system-doc — operation-gated, matcher derived per agent, alias kept (blast-radius decision 5) ([#366](https://github.com/lazynet/lazy-harness/issues/366)) ([4309633](https://github.com/lazynet/lazy-harness/commit/4309633a335f5410a861d96466522c39e0e96596))
* TranscriptReader carries model, message id and the cache TTL split; ingest meters Codex through its reader (ADR-053, supersedes ADR-051) ([#368](https://github.com/lazynet/lazy-harness/issues/368)) ([8b70b06](https://github.com/lazynet/lazy-harness/commit/8b70b06e4e47fab0127324d9e87502e81e7eb037))


### Documentation

* 0.71.0 release gate — coherence audit, Codex end-to-end follow-ups ([#360](https://github.com/lazynet/lazy-harness/issues/360)–[#368](https://github.com/lazynet/lazy-harness/issues/368) + B2) ([#370](https://github.com/lazynet/lazy-harness/issues/370)) ([6978747](https://github.com/lazynet/lazy-harness/commit/69787471f1bf17eff537601f287a3b5f2ab5cdd3))

## [0.70.0](https://github.com/lazynet/lazy-harness/compare/v0.69.0...v0.70.0) (2026-09-16)


### Features

* Codex TranscriptReader — measured rollout format, no goal_status ([#355](https://github.com/lazynet/lazy-harness/issues/355)) ([3bf8bdf](https://github.com/lazynet/lazy-harness/commit/3bf8bdfe5fd296f92bfa35a982aa1986093f67bf))
* CopilotAdapter — ADR-047, run-backed contract and probe script (step 11) ([#357](https://github.com/lazynet/lazy-harness/issues/357)) ([550e4c9](https://github.com/lazynet/lazy-harness/commit/550e4c94aab1b910556b6f82200a323bf8ed5323))
* FileEdit expresses a delete — ADR-046, apply_patch delete sections, reader audit ([#354](https://github.com/lazynet/lazy-harness/issues/354)) ([5d5945e](https://github.com/lazynet/lazy-harness/commit/5d5945eb919f217e41ce5612a2b1186d97564db0))
* lh doctor surfaces hook_events per profile — verdicts, operations, missing events (step 10) ([#358](https://github.com/lazynet/lazy-harness/issues/358)) ([69f896c](https://github.com/lazynet/lazy-harness/commit/69f896c8133bee4a9416dd4801ca0e02e820ec5e))


### Documentation

* 0.70.0 release gate — coherence audit, wave-2 follow-ups ([#354](https://github.com/lazynet/lazy-harness/issues/354)/[#355](https://github.com/lazynet/lazy-harness/issues/355)/[#357](https://github.com/lazynet/lazy-harness/issues/357)/[#358](https://github.com/lazynet/lazy-harness/issues/358)) ([#359](https://github.com/lazynet/lazy-harness/issues/359)) ([72d1992](https://github.com/lazynet/lazy-harness/commit/72d1992a19dcffee7c42b76fdadc80c8b1470b20))

## [0.69.0](https://github.com/lazynet/lazy-harness/compare/v0.68.0...v0.69.0) (2026-09-16)


### Features

* launches event table — the multi-agent kill criteria's thermometer ([#346](https://github.com/lazynet/lazy-harness/issues/346)) ([611fa87](https://github.com/lazynet/lazy-harness/commit/611fa87cc91fe1f04ddb8255a33c845938b2cd75))
* the credential boundary — ADR-045, F2 and the preflight false FAIL ([#351](https://github.com/lazynet/lazy-harness/issues/351)) ([2793090](https://github.com/lazynet/lazy-harness/commit/27930906ab6b16b52016438ba42d0ec414b32098))
* the real CodexAdapter — Codex's native edit path, end to end ([#348](https://github.com/lazynet/lazy-harness/issues/348)) ([1de385c](https://github.com/lazynet/lazy-harness/commit/1de385c8858a1ee67f7d96549da51b4245c6d835))


### Bug Fixes

* close F1 — segment-scoped allow_patterns and git global-option matching ([#347](https://github.com/lazynet/lazy-harness/issues/347)) ([95190bd](https://github.com/lazynet/lazy-harness/commit/95190bd053572a575ce5361fe7a3929821fcec50))


### Documentation

* 0.69.0 release gate — coherence audit, F2 and preflight closed, ADR-045 cites ([#353](https://github.com/lazynet/lazy-harness/issues/353)) ([5ac5ab9](https://github.com/lazynet/lazy-harness/commit/5ac5ab93706addb572941d74e18f3519877328c4))
* post-0.68.0 backlog and design follow-ups ([#346](https://github.com/lazynet/lazy-harness/issues/346)/[#347](https://github.com/lazynet/lazy-harness/issues/347)/[#348](https://github.com/lazynet/lazy-harness/issues/348)) ([#350](https://github.com/lazynet/lazy-harness/issues/350)) ([055a74f](https://github.com/lazynet/lazy-harness/commit/055a74f41b93c997980e13ac3050b65024efb25f))
* record probes 5-8 in codex-evidence.md ([#352](https://github.com/lazynet/lazy-harness/issues/352)) ([830482e](https://github.com/lazynet/lazy-harness/commit/830482e55628236971320601a7e8046571092523))

## [0.68.0](https://github.com/lazynet/lazy-harness/compare/v0.67.3...v0.68.0) (2026-09-16)


### Features

* multi-file config planning — several targets, explicit deletes, and the mtime/size abort ([#341](https://github.com/lazynet/lazy-harness/issues/341)) ([7585c7c](https://github.com/lazynet/lazy-harness/commit/7585c7cb08bd3647889dc3b94cef4421ed40bda8))
* resolve the agent per profile across the tree ([#342](https://github.com/lazynet/lazy-harness/issues/342)) ([4f87d55](https://github.com/lazynet/lazy-harness/commit/4f87d55264209eba81d8541fe2c0e54bdb5a92c7))
* system docs by role — system_docs() replaces system_doc_name() ([#344](https://github.com/lazynet/lazy-harness/issues/344)) ([7169ccc](https://github.com/lazynet/lazy-harness/commit/7169ccc144d6852bab230d20846d11afef4f2b7b))


### Documentation

* register the 2026-09-16 codebase audit's ten findings in the backlog ([#340](https://github.com/lazynet/lazy-harness/issues/340)) ([b16ffb5](https://github.com/lazynet/lazy-harness/commit/b16ffb530f9ac17cd688a9f84a60ed57175a076b))
* release gate for 0.68.0 — roadmap ADR-042/043, status block, stale citations ([#345](https://github.com/lazynet/lazy-harness/issues/345)) ([7f76004](https://github.com/lazynet/lazy-harness/commit/7f76004aff7df3e61188db069135ee80413af433))
* scaffold Codex edit-dialect evidence and probes ([#339](https://github.com/lazynet/lazy-harness/issues/339)) ([c9c0c7d](https://github.com/lazynet/lazy-harness/commit/c9c0c7d55baa0adeac78babeecc04f7611395060))

## [0.67.3](https://github.com/lazynet/lazy-harness/compare/v0.67.2...v0.67.3) (2026-09-16)


### Bug Fixes

* match security denylist rules in command position only ([#335](https://github.com/lazynet/lazy-harness/issues/335)) ([e1085e9](https://github.com/lazynet/lazy-harness/commit/e1085e96897ee8f0691f7dff5c1d168e96233692))
* resolve the F7 gate binary to an absolute path before its children look it up ([cd8caa7](https://github.com/lazynet/lazy-harness/commit/cd8caa7a2eee8bd80a82a852323d5120cee0f286))


### Documentation

* reconcile nine drifted claims across five accepted ADRs ([#334](https://github.com/lazynet/lazy-harness/issues/334)) ([1da448b](https://github.com/lazynet/lazy-harness/commit/1da448b0f80d93d1fd93f99bd289080cd94faabd))
* record the resolve_binary recursion guard as an ordering, not a filter ([#333](https://github.com/lazynet/lazy-harness/issues/333)) ([61f3c53](https://github.com/lazynet/lazy-harness/commit/61f3c533452259de2046b58d3791b8f8127c0e87))
* **roadmap:** correct the F7 asserted count the migration moved ([4bc4744](https://github.com/lazynet/lazy-harness/commit/4bc47449ddb521689e37404519dc6a12de0c2839))

## [0.67.2](https://github.com/lazynet/lazy-harness/compare/v0.67.1...v0.67.2) (2026-09-16)


### Bug Fixes

* fire the exec timeout on the agent's progress, not a wall clock ([#321](https://github.com/lazynet/lazy-harness/issues/321)) ([b994a89](https://github.com/lazynet/lazy-harness/commit/b994a89efeac6cad71594644271534d5dd84076f))
* key the matcher-coverage gate on declared operations, not source text ([#320](https://github.com/lazynet/lazy-harness/issues/320)) ([5bb6853](https://github.com/lazynet/lazy-harness/commit/5bb6853cfae22726ef81afa78112e9a48fd3f277))
* make the queue and metrics readers resolve the profile their writers use ([#313](https://github.com/lazynet/lazy-harness/issues/313)) ([1425ccc](https://github.com/lazynet/lazy-harness/commit/1425ccc643ed360e1b9409da504ade5ea5d21668))
* serialise PreCompact additional context as plain text ([#305](https://github.com/lazynet/lazy-harness/issues/305)) ([65511a1](https://github.com/lazynet/lazy-harness/commit/65511a19276527a4f58eb7ed305609acfc3b0aa1))


### Refactors

* collapse the builtin migration flag and its second dispatch ([#330](https://github.com/lazynet/lazy-harness/issues/330)) ([939e258](https://github.com/lazynet/lazy-harness/commit/939e258702eae9b3be71c9cd0c12b7059f46b176))
* migrate compound-loop onto the HookEvent contract ([#311](https://github.com/lazynet/lazy-harness/issues/311)) ([df737e5](https://github.com/lazynet/lazy-harness/commit/df737e5e6e75939bd1dbb78332e0ebc6a7f9c849))
* migrate herdr-context-gauge onto the HookEvent contract ([#319](https://github.com/lazynet/lazy-harness/issues/319)) ([3249c0e](https://github.com/lazynet/lazy-harness/commit/3249c0e8a7a60edc4f53492d5d92a25972804c92))
* migrate post-tool-use-ansible-lint onto the HookEvent contract ([#324](https://github.com/lazynet/lazy-harness/issues/324)) ([7d4f0cc](https://github.com/lazynet/lazy-harness/commit/7d4f0cc63dd6a31b1f0ab32d2e470686f8f5a5e7))
* migrate post-tool-use-format onto the HookEvent contract ([#322](https://github.com/lazynet/lazy-harness/issues/322)) ([005edd4](https://github.com/lazynet/lazy-harness/commit/005edd451b2a6b9cbd2e2196b8a2022b231258f8))
* migrate post-tool-use-sync-claude onto the HookEvent contract ([#323](https://github.com/lazynet/lazy-harness/issues/323)) ([4cc5506](https://github.com/lazynet/lazy-harness/commit/4cc550639c21eb7ea8c4c9bf98332aaafe505c95))
* migrate pre-compact onto the HookEvent contract ([#314](https://github.com/lazynet/lazy-harness/issues/314)) ([75bedaa](https://github.com/lazynet/lazy-harness/commit/75bedaa3d19453b8aadb14cbdf74a6fee7159f97))
* migrate pre-tool-use-git-scope onto the HookEvent contract ([#326](https://github.com/lazynet/lazy-harness/issues/326)) ([61fb5f0](https://github.com/lazynet/lazy-harness/commit/61fb5f0a5178a44044c66cdb77580b4ce53516cb))
* migrate pre-tool-use-memory-size onto the HookEvent contract ([#327](https://github.com/lazynet/lazy-harness/issues/327)) ([571d0bb](https://github.com/lazynet/lazy-harness/commit/571d0bb2b898d4508b84f0c470b5c1428e54e763))
* migrate pre-tool-use-read-size onto the HookEvent contract ([#325](https://github.com/lazynet/lazy-harness/issues/325)) ([d1adb76](https://github.com/lazynet/lazy-harness/commit/d1adb76a2cf4298e12793280b59dea9d8437b189))
* migrate session-end to the HookEvent contract ([#310](https://github.com/lazynet/lazy-harness/issues/310)) ([d50dcb0](https://github.com/lazynet/lazy-harness/commit/d50dcb0513f24b326237f520eb2b205362202b75))
* migrate session-export onto the HookEvent contract ([#309](https://github.com/lazynet/lazy-harness/issues/309)) ([363d0e7](https://github.com/lazynet/lazy-harness/commit/363d0e782929bcb25ba898ec1e51b09f070d1283))
* migrate session-start-preflight onto the HookEvent contract ([#315](https://github.com/lazynet/lazy-harness/issues/315)) ([115caa4](https://github.com/lazynet/lazy-harness/commit/115caa49bbae7a9616898ac680eab1078d513d56))
* migrate user-prompt-goal onto the HookEvent contract ([#316](https://github.com/lazynet/lazy-harness/issues/316)) ([eddbd95](https://github.com/lazynet/lazy-harness/commit/eddbd9517ce6648ba796be9a3dc1b9b11bb29928))
* take the hook event rather than stdin in engram-persist ([#312](https://github.com/lazynet/lazy-harness/issues/312)) ([79d7d37](https://github.com/lazynet/lazy-harness/commit/79d7d379dd3ab617dfd4751faca7010e7f91752f))
* take the transcript path rather than the payload in shared helpers ([#306](https://github.com/lazynet/lazy-harness/issues/306)) ([8008a7e](https://github.com/lazynet/lazy-harness/commit/8008a7e8496729513ff67aa8e1d50c00e54495cf))


### Documentation

* accept ADR-041 and close the step 4 contract gate ([#302](https://github.com/lazynet/lazy-harness/issues/302)) ([6c76481](https://github.com/lazynet/lazy-harness/commit/6c764811cd9cb9ed1799735532c4ac406ac78a6d))
* correct six ADR and gate claims the step 5 migrations outdated ([#332](https://github.com/lazynet/lazy-harness/issues/332)) ([3fab60f](https://github.com/lazynet/lazy-harness/commit/3fab60f2d9df32486f2f92fb5bc5a31fd8f2df39))
* correct the dead pre-compact transcript parser claim ([1e602f2](https://github.com/lazynet/lazy-harness/commit/1e602f2f9f34cae21cbc0a6a6bc6aefaa1e4f6e2))
* correct two drifted claims on the hooks page ([#329](https://github.com/lazynet/lazy-harness/issues/329)) ([fffe2e3](https://github.com/lazynet/lazy-harness/commit/fffe2e34febd18ff7ae2079236e4fb13655ac0ae))
* mark the step 5 plan's backlog-fix item as already done ([4aa3cde](https://github.com/lazynet/lazy-harness/commit/4aa3cde02bde2669038b7e7b5a7e4e116e0aabd9))
* plan step 5 and record the three narrowings it inherits ([#304](https://github.com/lazynet/lazy-harness/issues/304)) ([083d1b2](https://github.com/lazynet/lazy-harness/commit/083d1b20d530c0a8c90e7601051bb24873c45b6b))
* raise wave A's four cross-cutting findings into the step 5 plan ([db9d6ba](https://github.com/lazynet/lazy-harness/commit/db9d6ba955ccd91cbc3202b29baed5a8950a9f4d))
* rightsize CLAUDE.md by moving gate evidence into the incident ledger ([#331](https://github.com/lazynet/lazy-harness/issues/331)) ([798016c](https://github.com/lazynet/lazy-harness/commit/798016c82c3495ac209a27b60a267c213a72d9a6))

## [0.67.1](https://github.com/lazynet/lazy-harness/compare/v0.67.0...v0.67.1) (2026-09-15)


### Bug Fixes

* route hook logs to the profile the hook ran under ([#300](https://github.com/lazynet/lazy-harness/issues/300)) ([c19f193](https://github.com/lazynet/lazy-harness/commit/c19f193f40b41d27bb88b55e7f3a57312b7284c1))

  Route the context-inject startup log and pre-tool-use-security block log
  through the invoked profile when the adapter environment variable is absent.
  Eight other logging builtins and the compound-loop worker still resolve
  globally; their migration remains pending.


### Documentation

* close the 0.67.1 pre-release coherence findings ([#301](https://github.com/lazynet/lazy-harness/issues/301)) ([3dfdb34](https://github.com/lazynet/lazy-harness/commit/3dfdb342f7f4f1c8f7a8f48ded73cc55e86b5555))
* merge the silent-dropout and probe-first gates, pruning CLAUDE.md to fit ([#298](https://github.com/lazynet/lazy-harness/issues/298)) ([2a3226e](https://github.com/lazynet/lazy-harness/commit/2a3226e9de116b0731fefe8eaeca1e9c858b7975))

## [0.67.0](https://github.com/lazynet/lazy-harness/compare/v0.66.0...v0.67.0) (2026-09-15)


### Features

* skip hooks whose declared signals the profile's agent cannot deliver ([#295](https://github.com/lazynet/lazy-harness/issues/295)) ([37064a2](https://github.com/lazynet/lazy-harness/commit/37064a21531c1651e3d4f0a07fa5c502c0ae80bd))


### Bug Fixes

* de-flake the sink freshness doctor test and gate on ruff format ([#296](https://github.com/lazynet/lazy-harness/issues/296)) ([4df42fb](https://github.com/lazynet/lazy-harness/commit/4df42fb336dd86ad04ec29db38a6636a34798e46))
* read the adapter name as a property when refusing a plannerless profile ([#294](https://github.com/lazynet/lazy-harness/issues/294)) ([016c8df](https://github.com/lazynet/lazy-harness/commit/016c8df8f5bdad4e5ef4f3081a4c545076be19e7))
* resolve the agent per profile in the runner, the symlink deploy and the runtime dir ([#292](https://github.com/lazynet/lazy-harness/issues/292)) ([062eb1e](https://github.com/lazynet/lazy-harness/commit/062eb1e9775ae7d9b04ec1b69fea385c457b14c9))

## [0.66.0](https://github.com/lazynet/lazy-harness/compare/v0.65.0...v0.66.0) (2026-09-15)


### Features

* **agents:** throwaway CodexAdapter and the two generators off the Protocol ([#290](https://github.com/lazynet/lazy-harness/issues/290)) ([0ce93a2](https://github.com/lazynet/lazy-harness/commit/0ce93a2ff48f4b0d2ac4a45621f3e0fc57965a95))
* **doctor:** name each deployed hook's missing transcript signals ([#289](https://github.com/lazynet/lazy-harness/issues/289)) ([f720fbc](https://github.com/lazynet/lazy-harness/commit/f720fbcc81b56b958bdb6704c818f5e71d7b41b0))


### Documentation

* add the hook-wiring and guard-coverage gates ([#287](https://github.com/lazynet/lazy-harness/issues/287)) ([13e4a14](https://github.com/lazynet/lazy-harness/commit/13e4a1452b1c89cf19a0cd3c0b28852cd0c733cd))
* reconcile the specs with what steps 3 and 4 shipped ([#291](https://github.com/lazynet/lazy-harness/issues/291)) ([c0dd40e](https://github.com/lazynet/lazy-harness/commit/c0dd40ea4aec9c8c74010c85c10b3cef663b2f2e))

## [0.65.0](https://github.com/lazynet/lazy-harness/compare/v0.64.0...v0.65.0) (2026-09-15)


### Features

* **agents:** implement ConfigPlanner in ClaudeCodeAdapter ([#283](https://github.com/lazynet/lazy-harness/issues/283)) ([511f9d9](https://github.com/lazynet/lazy-harness/commit/511f9d9b68b1e144bdc3a6b591571981e5e3e936))
* **deploy:** add --profile to deploy a single profile in isolation ([#282](https://github.com/lazynet/lazy-harness/issues/282)) ([035d62f](https://github.com/lazynet/lazy-harness/commit/035d62f5f8a90035cccbb75d17410cbd4062710b))
* **deploy:** drive config deployment through the adapter's plan_config ([#285](https://github.com/lazynet/lazy-harness/issues/285)) ([6d4a0b5](https://github.com/lazynet/lazy-harness/commit/6d4a0b52885671937ec470e68430bbe67c38e9c5))


### Documentation

* reconcile the specs with what step 3 shipped ([#286](https://github.com/lazynet/lazy-harness/issues/286)) ([d1fcf63](https://github.com/lazynet/lazy-harness/commit/d1fcf63153f7e8d381c66eaf266764f5709196c5))

## [0.64.0](https://github.com/lazynet/lazy-harness/compare/v0.63.0...v0.64.0) (2026-09-14)


### Features

* **deploy:** snapshot and rollback for lh deploy ([#279](https://github.com/lazynet/lazy-harness/issues/279)) ([47e536c](https://github.com/lazynet/lazy-harness/commit/47e536c1720ec98f47af191d4efeea96fd1b6577))
* per-profile harness binary ([#276](https://github.com/lazynet/lazy-harness/issues/276)) ([d844ca7](https://github.com/lazynet/lazy-harness/commit/d844ca7a48d0f5ceb835c679ce9beac5103d6ae6))


### Bug Fixes

* **build:** hold specs/workflow to the --frozen rule too ([#281](https://github.com/lazynet/lazy-harness/issues/281)) ([707be70](https://github.com/lazynet/lazy-harness/commit/707be7089afc84cfb5a194dad21adb5fa9a61cb0))
* **build:** pass --frozen to every prescribed uv run ([#280](https://github.com/lazynet/lazy-harness/issues/280)) ([35778ea](https://github.com/lazynet/lazy-harness/commit/35778eaae8ac2563acc5409fed6451b6da7240b7))
* check doc flags against the click tree, and point --memory-dir help at the store ([#278](https://github.com/lazynet/lazy-harness/issues/278)) ([1d26e67](https://github.com/lazynet/lazy-harness/commit/1d26e67e7baaaab856ad57a7152f7d6165ebd982))


### Documentation

* **deploy:** describe the snapshot that precedes every deploy ([f620dcc](https://github.com/lazynet/lazy-harness/commit/f620dcc90e31a63dd840dcdcec24bea656720fc7))

## [0.63.0](https://github.com/lazynet/lazy-harness/compare/v0.62.0...v0.63.0) (2026-09-14)


### Features

* **agents:** TranscriptReader, and stop-verify-guard consumes GOAL_STATUS ([#273](https://github.com/lazynet/lazy-harness/issues/273)) ([4955c48](https://github.com/lazynet/lazy-harness/commit/4955c480068ef90dbd7ad7ad77d17eab2f831e43))


### Bug Fixes

* warn on the ADR-033 backend form only when a config declares it ([#274](https://github.com/lazynet/lazy-harness/issues/274)) ([9591b23](https://github.com/lazynet/lazy-harness/commit/9591b23e53beda3786380831029c26358ef09251))


### Documentation

* **adr:** note that the ADR-033 deprecation warning is gated on declaration ([#275](https://github.com/lazynet/lazy-harness/issues/275)) ([9a6bbdd](https://github.com/lazynet/lazy-harness/commit/9a6bbdd188430e936fff590ff863ad577000f1e9))
* **backlog:** move the Claude Code TranscriptReader item to Done ([7521084](https://github.com/lazynet/lazy-harness/commit/7521084f4ba96d4f007ce35d09d89d9ea8818548))
* **backlog:** record that [hooks.*].external cannot express a per-profile command ([d43e50c](https://github.com/lazynet/lazy-harness/commit/d43e50c46d62fa79de573104ef490679c525645a))
* **backlog:** record the ensure_ascii mismatch between deploy and the settings merge ([132dcd2](https://github.com/lazynet/lazy-harness/commit/132dcd2e065fdd81195d9f549c5c5ae363f54b66))
* **config:** scope the [compound_loop] deprecation warning to declared keys ([8d2c908](https://github.com/lazynet/lazy-harness/commit/8d2c90865a9888f62994182090fa5f40ef12b742))
* **design:** align HookOutput.stdout to the shipped str | None ([fa4ef2d](https://github.com/lazynet/lazy-harness/commit/fa4ef2d61094f25b035de2f698ad49fbe8e79791))
* **design:** correct the step and the count for deleting the claude-code literals ([11dd203](https://github.com/lazynet/lazy-harness/commit/11dd203d12909559efb804a5fe416bf92455f197))
* **design:** fold the 2026-09-14 binary research into the multi-agent design ([23b5607](https://github.com/lazynet/lazy-harness/commit/23b5607af1ba3e5aef9cfe57f3fffa1a417f2d1a))
* **design:** name the prior label of every swept Copilot row ([647586e](https://github.com/lazynet/lazy-harness/commit/647586e97ae808466cd10eae292cb1231d22206e))
* **design:** re-pin decision 11 to the shipped TranscriptReader ([240cf67](https://github.com/lazynet/lazy-harness/commit/240cf67db7809665139f15ee1ec76a7afb4ca7dc))
* **design:** record the measured session directories in the blast-radius design ([b3d1d7a](https://github.com/lazynet/lazy-harness/commit/b3d1d7a8079344f875f3b82cf9120eaf67e10ffd))
* **design:** relabel the measured rows of the Copilot 1.0.83 matrix column ([8e37b5c](https://github.com/lazynet/lazy-harness/commit/8e37b5c5dec5249f5837347f89fb81d125eac433))
* **design:** repin Copilot's hook events to the measured 1.0.83 list ([43d456d](https://github.com/lazynet/lazy-harness/commit/43d456dbca97baadfa7880ec138a9ad12484803e))
* **design:** resolve the Copilot deny contradiction — top-level verdict only ([a0bf55a](https://github.com/lazynet/lazy-harness/commit/a0bf55ae8aa9138c0f9ff67720290be82784e887))
* **design:** withdraw the unverified Copilot compat-mode tool mapping ([d27e83d](https://github.com/lazynet/lazy-harness/commit/d27e83d8c445ba06582094b23b58a26b56a42ae8))
* **hooks:** describe stop-verify-guard goal detection through TranscriptReader ([bbcdaa3](https://github.com/lazynet/lazy-harness/commit/bbcdaa3b7ef70697b8dde25b64a9b1e94a0296b7))
* **roadmap:** restate the extension-point contract trigger ([7d860af](https://github.com/lazynet/lazy-harness/commit/7d860afbf550bbdfa3ca87a435fa52dc42095e75))

## [0.62.0](https://github.com/lazynet/lazy-harness/compare/v0.61.0...v0.62.0) (2026-09-14)


### Features

* **hooks:** lh hook becomes the runner, three builtins on the event contract ([#271](https://github.com/lazynet/lazy-harness/issues/271)) ([b2864b1](https://github.com/lazynet/lazy-harness/commit/b2864b1ed37b3e2cc0025653b09163450b937dd2))


### Bug Fixes

* compare merged-branch files one at a time in /cleanup-worktree ([#269](https://github.com/lazynet/lazy-harness/issues/269)) ([c82fd93](https://github.com/lazynet/lazy-harness/commit/c82fd93a28f919bd9dd3ab0a2d69b22f673f5eb7))

## [0.61.0](https://github.com/lazynet/lazy-harness/compare/v0.60.0...v0.61.0) (2026-09-14)


### Features

* freeze the canonical hook contract in agents/base.py ([30d0954](https://github.com/lazynet/lazy-harness/commit/30d09545f4001e899363d491aaa1077025df61f0))


### Bug Fixes

* emit systemMessage at the top level in the last three builtins ([f7a2432](https://github.com/lazynet/lazy-harness/commit/f7a2432e01b2ae9736da4ced470aa618a60048a8))

## [0.60.0](https://github.com/lazynet/lazy-harness/compare/v0.59.0...v0.60.0) (2026-09-14)


### Features

* ground the multi-agent hook contract — step 0, per-profile agents, artifact versions ([968195e](https://github.com/lazynet/lazy-harness/commit/968195e7117a4ec7363173ad8fe0f756437ae411))


### Documentation

* add the behaviour-not-names verification gate and its incident ([#264](https://github.com/lazynet/lazy-harness/issues/264)) ([c646008](https://github.com/lazynet/lazy-harness/commit/c64600806532558f5b29d632c38580d001c2b768))
* **design:** add staging and rollback to the blast radius spec ([d3cea73](https://github.com/lazynet/lazy-harness/commit/d3cea7323218d276d2737d490faadf21e18fe828))
* **design:** add the multi-agent blast radius outside the harness seam ([3f8dcf8](https://github.com/lazynet/lazy-harness/commit/3f8dcf8f9dfd4815ccc69773532a65d84edc9ed4))
* **design:** close the blast radius open questions that were judgements ([202d1d2](https://github.com/lazynet/lazy-harness/commit/202d1d2eec254db30543497cc29109d25fcc161f))
* **design:** close the contract gaps found in the second review ([3558905](https://github.com/lazynet/lazy-harness/commit/355890531192c454beb9efb782e1a5d538289aee))
* **design:** correct both multi-agent specs after the third external review ([3218f0e](https://github.com/lazynet/lazy-harness/commit/3218f0eaee3528fc981d4a2e151c2dc2071523a3))
* **design:** revise multi-agent design after external review ([59d3a78](https://github.com/lazynet/lazy-harness/commit/59d3a78e15d7ba5e82cb8ef9b2b0cd362168316a))
* scope the release-flow claims to what was measured ([3c7f899](https://github.com/lazynet/lazy-harness/commit/3c7f899efa5e29dd99299f488db8858f4b08a024))

## [0.59.0](https://github.com/lazynet/lazy-harness/compare/v0.58.1...v0.59.0) (2026-09-13)


### Features

* **metrics:** price fable 5.1 and mythos 5.1 ([#262](https://github.com/lazynet/lazy-harness/issues/262)) ([9868a32](https://github.com/lazynet/lazy-harness/commit/9868a32ac462d6c2e15aa14ce7c7728e1535e9ea))


### Documentation

* design for extending the harness beyond Claude Code ([11d5207](https://github.com/lazynet/lazy-harness/commit/11d5207e2f488278d28e206631f1c951a0443041))
* **design:** revise multi-agent harness design after audit against binaries and code ([708d1e5](https://github.com/lazynet/lazy-harness/commit/708d1e5c8bc063e139ac25af089d30e99f08cdc9))

## [0.58.1](https://github.com/lazynet/lazy-harness/compare/v0.58.0...v0.58.1) (2026-09-12)


### Documentation

* make the documentation describe the code that ships ([#258](https://github.com/lazynet/lazy-harness/issues/258)) ([9d9e631](https://github.com/lazynet/lazy-harness/commit/9d9e6318ad22985161c6708b59b09df94136c84a))

## [0.58.0](https://github.com/lazynet/lazy-harness/compare/v0.57.2...v0.58.0) (2026-09-12)


### Features

* surface cache tokens on their own row in lh status ([#255](https://github.com/lazynet/lazy-harness/issues/255)) ([56c4eda](https://github.com/lazynet/lazy-harness/commit/56c4eda3c4fe5b85fd458e0bde4a378429094cd4))
* warn once when a session closes above the rotate threshold ([#256](https://github.com/lazynet/lazy-harness/issues/256)) ([17d9e74](https://github.com/lazynet/lazy-harness/commit/17d9e7481d05c2405acde969a224094d0522a3c7))


### Bug Fixes

* emit systemMessage at the top level, not nested ([#257](https://github.com/lazynet/lazy-harness/issues/257)) ([fffb822](https://github.com/lazynet/lazy-harness/commit/fffb822936d1ad91a94151a050aa60862e36bbe7))


### Documentation

* **backlog:** close stop-verify-guard and record the CT hook audit ([0222c1a](https://github.com/lazynet/lazy-harness/commit/0222c1a6b08db7aa11ea724cbd5c0d0af6658b47))

## [0.57.2](https://github.com/lazynet/lazy-harness/compare/v0.57.1...v0.57.2) (2026-09-11)


### Documentation

* **backlog:** record the security matcher deploy on both machines ([a54729b](https://github.com/lazynet/lazy-harness/commit/a54729bd93536e1700d21da2541b4f82ac1f8ea7))

## [0.57.1](https://github.com/lazynet/lazy-harness/compare/v0.57.0...v0.57.1) (2026-09-11)


### Bug Fixes

* deploy the security hook for every tool it inspects ([8959e52](https://github.com/lazynet/lazy-harness/commit/8959e524f742ab0dc2bd9c9fef795583d95af080))


### Documentation

* **backlog:** record two hooks that ship without running ([6b27e37](https://github.com/lazynet/lazy-harness/commit/6b27e37ae8ca0070c32e147868cd812a882baae1))

## [0.57.0](https://github.com/lazynet/lazy-harness/compare/v0.56.1...v0.57.0) (2026-09-11)


### Features

* add the verify_ran producer stop-verify-guard waits for ([#251](https://github.com/lazynet/lazy-harness/issues/251)) ([0803af4](https://github.com/lazynet/lazy-harness/commit/0803af49907059137c92bc69a56931b08304d4c2))
* block unsafe git stash from inside a worktree ([#247](https://github.com/lazynet/lazy-harness/issues/247)) ([96f0fa5](https://github.com/lazynet/lazy-harness/commit/96f0fa5511dcadc475bb1beca77ba952d64bc85f))
* report a dead login or a shadowed tool at session start ([#250](https://github.com/lazynet/lazy-harness/issues/250)) ([dff12ce](https://github.com/lazynet/lazy-harness/commit/dff12ce01bc6fdc532c2bfda1d959ed4b52a93d8))


### Bug Fixes

* catch an unsafe stash from the main checkout too ([#249](https://github.com/lazynet/lazy-harness/issues/249)) ([23ed430](https://github.com/lazynet/lazy-harness/commit/23ed430b9542fb81a56c3d100bef9b36c479cc20))


### Documentation

* state the contract the new hooks actually implement ([#252](https://github.com/lazynet/lazy-harness/issues/252)) ([8488d67](https://github.com/lazynet/lazy-harness/commit/8488d67b8f4d31dd1e0f51ea90f3caa5396e5d41))

## [0.56.1](https://github.com/lazynet/lazy-harness/compare/v0.56.0...v0.56.1) (2026-09-11)


### Documentation

* merge four accepted claude-md proposals into the verification gates ([#243](https://github.com/lazynet/lazy-harness/issues/243)) ([f6cc3f3](https://github.com/lazynet/lazy-harness/commit/f6cc3f3aa86a9252ccacd3036db0f249a66fd1e1))
* reconcile the roadmap and compound-loop page with the code ([a83dae2](https://github.com/lazynet/lazy-harness/commit/a83dae28038e364217348b89da6d86aa7f62f1a9))
* rightsize CLAUDE.md below the 12KB governance budget ([#245](https://github.com/lazynet/lazy-harness/issues/245)) ([63444fa](https://github.com/lazynet/lazy-harness/commit/63444fa6c10f4359ceff36acfe6acc1a4958c84e))
* split the verification-gates ledger into checks and evidence ([#246](https://github.com/lazynet/lazy-harness/issues/246)) ([c5f9386](https://github.com/lazynet/lazy-harness/commit/c5f9386cc4ce95d197d25252ec0f3fe6111c2e59))

## [0.56.0](https://github.com/lazynet/lazy-harness/compare/v0.55.0...v0.56.0) (2026-09-10)


### Features

* September harness improvements — measurement, memory decay, contract rightsizing ([#242](https://github.com/lazynet/lazy-harness/issues/242)) ([c71b129](https://github.com/lazynet/lazy-harness/commit/c71b129821b67cd33a3026ed70ceb5d927710731))


### Documentation

* reconcile ADR-008, ADR-033 and ADR-035 with the code they describe ([#240](https://github.com/lazynet/lazy-harness/issues/240)) ([5d09907](https://github.com/lazynet/lazy-harness/commit/5d09907d1607d161128ddd02909c8cdb11ad0a2f))
* spec the builtin-hook import-guard population fix ([6c94663](https://github.com/lazynet/lazy-harness/commit/6c9466313f1b8cdebca20c7830caac1a3e9067fd))

## [0.55.0](https://github.com/lazynet/lazy-harness/compare/v0.54.1...v0.55.0) (2026-09-09)


### Features

* route inference by role through lh exec ([#238](https://github.com/lazynet/lazy-harness/issues/238)) ([01cff53](https://github.com/lazynet/lazy-harness/commit/01cff536c25a8f493cccb73b5a29d00fe8ff50db))

## [0.54.1](https://github.com/lazynet/lazy-harness/compare/v0.54.0...v0.54.1) (2026-09-08)


### Bug Fixes

* earn superseded by content instead of by a non-empty directory ([#236](https://github.com/lazynet/lazy-harness/issues/236)) ([a5cf8a0](https://github.com/lazynet/lazy-harness/commit/a5cf8a069fa73c57da1f229244af7ba158e97ce0))

## [0.54.0](https://github.com/lazynet/lazy-harness/compare/v0.53.0...v0.54.0) (2026-09-08)


### Features

* stop the claude-md proposal queue from accumulating ([#234](https://github.com/lazynet/lazy-harness/issues/234)) ([cf46613](https://github.com/lazynet/lazy-harness/commit/cf4661300600f699380380ddb1dcb59d4fe421e4))

## [0.53.0](https://github.com/lazynet/lazy-harness/compare/v0.52.0...v0.53.0) (2026-09-03)


### Features

* guard secret paths on file tools instead of Read() deny rules ([#232](https://github.com/lazynet/lazy-harness/issues/232)) ([b5ce502](https://github.com/lazynet/lazy-harness/commit/b5ce502c92f67a8a75339508468183adb83dfef4))

## [0.52.0](https://github.com/lazynet/lazy-harness/compare/v0.51.1...v0.52.0) (2026-09-02)


### Features

* add lh memory status ([#230](https://github.com/lazynet/lazy-harness/issues/230)) ([e799dce](https://github.com/lazynet/lazy-harness/commit/e799dceaaee5be0503a38d3019ce0b865ca43e70))

## [0.51.1](https://github.com/lazynet/lazy-harness/compare/v0.51.0...v0.51.1) (2026-09-02)


### Documentation

* record the monitoring schema's evolution in ADR-012 ([#228](https://github.com/lazynet/lazy-harness/issues/228)) ([27f2da8](https://github.com/lazynet/lazy-harness/commit/27f2da8e17ef87cfa384b00c5249e2ee54434161))

## [0.51.0](https://github.com/lazynet/lazy-harness/compare/v0.50.0...v0.51.0) (2026-08-31)


### Features

* add lh metrics backfill-host ([#225](https://github.com/lazynet/lazy-harness/issues/225)) ([4df62ba](https://github.com/lazynet/lazy-harness/commit/4df62ba1fb4cd5b1aa50c130627f849d6533c359))


### Bug Fixes

* account for a timed-out run and type a mute agent failure ([#224](https://github.com/lazynet/lazy-harness/issues/224)) ([c646f41](https://github.com/lazynet/lazy-harness/commit/c646f41df28f5f302ff863ff7f0140ec8d55cc15))

## [0.50.0](https://github.com/lazynet/lazy-harness/compare/v0.49.1...v0.50.0) (2026-08-31)


### Features

* add host and workload dimensions to metric events ([#223](https://github.com/lazynet/lazy-harness/issues/223)) ([3df6bb9](https://github.com/lazynet/lazy-harness/commit/3df6bb9956ac9a1c5833a6cc724e560d47389fdb))


### Documentation

* add ADR-037 for metric event schema v2 ([#221](https://github.com/lazynet/lazy-harness/issues/221)) ([919dfa7](https://github.com/lazynet/lazy-harness/commit/919dfa71d35c65e0fb9aaf54246d0bc54660d9b9))

## [0.49.1](https://github.com/lazynet/lazy-harness/compare/v0.49.0...v0.49.1) (2026-08-31)


### Bug Fixes

* price cache writes by TTL and correct sonnet-5 rates ([#219](https://github.com/lazynet/lazy-harness/issues/219)) ([4527e74](https://github.com/lazynet/lazy-harness/commit/4527e74f5c7df3dd8841b7f325805676c1e93c80))

## [0.49.0](https://github.com/lazynet/lazy-harness/compare/v0.48.1...v0.49.0) (2026-08-30)


### Features

* read systemd schedules in a declared timezone ([#216](https://github.com/lazynet/lazy-harness/issues/216)) ([d627ec7](https://github.com/lazynet/lazy-harness/commit/d627ec7ba3b56a487d5e757b7a5e293caace1f95))

## [0.48.1](https://github.com/lazynet/lazy-harness/compare/v0.48.0...v0.48.1) (2026-08-26)


### Bug Fixes

* fold worktrees into their main repo in metrics project names ([#214](https://github.com/lazynet/lazy-harness/issues/214)) ([33ea00b](https://github.com/lazynet/lazy-harness/commit/33ea00b3855b2827eb9649c6b53cce323da37a16))

## [0.48.0](https://github.com/lazynet/lazy-harness/compare/v0.47.1...v0.48.0) (2026-08-25)


### Features

* headless invocation seam and lh exec ([#209](https://github.com/lazynet/lazy-harness/issues/209)) ([b280e9e](https://github.com/lazynet/lazy-harness/commit/b280e9eff16068c883a927bb48d877aa3875e496))

## [0.47.1](https://github.com/lazynet/lazy-harness/compare/v0.47.0...v0.47.1) (2026-08-25)


### Bug Fixes

* stop the metrics outbox from re-delivering its head forever ([#210](https://github.com/lazynet/lazy-harness/issues/210)) ([3a51fcc](https://github.com/lazynet/lazy-harness/commit/3a51fcc8e1fd8d26429e35821c4135e93732db8f))

## [0.47.0](https://github.com/lazynet/lazy-harness/compare/v0.46.0...v0.47.0) (2026-08-25)


### Features

* report sink delivery health in lh doctor ([#207](https://github.com/lazynet/lazy-harness/issues/207)) ([5b4e339](https://github.com/lazynet/lazy-harness/commit/5b4e33951383930b32f73a5ee354fe7691ee8738))

## [0.46.0](https://github.com/lazynet/lazy-harness/compare/v0.45.1...v0.46.0) (2026-08-24)


### Features

* emit the goal declaration verdict the baseline was missing ([32896e5](https://github.com/lazynet/lazy-harness/commit/32896e50b58fa69b7c59a5dde108075fcf18fa82))
* read a metrics sink URL from a secrets file when the environment is bare ([b911bf1](https://github.com/lazynet/lazy-harness/commit/b911bf1a1a6fb5b504327d3c3054f8a2575ea020))
* report metrics sink freshness in doctor ([d0ec6f0](https://github.com/lazynet/lazy-harness/commit/d0ec6f0593158bc802b25287a7ca5873256b21aa))


### Bug Fixes

* isolate the test suite from the real home directory ([96ec145](https://github.com/lazynet/lazy-harness/commit/96ec145a53d50a07874b38a256c93d2e54fb4731))
* key a --separate-git-dir checkout on its remote ([b4aa1ff](https://github.com/lazynet/lazy-harness/commit/b4aa1fff715a636955d7204530c7a61399f922ae))
* stop grading the engram protocol as a session failure ([1a9ac09](https://github.com/lazynet/lazy-harness/commit/1a9ac09be96234704779f57a48ff91ae71dae7b5))


### Documentation

* merge the accepted governance proposals into CLAUDE.md ([5219707](https://github.com/lazynet/lazy-harness/commit/52197071e84095af0e0d3c7a84f92fcbb411163c))

## [0.45.1](https://github.com/lazynet/lazy-harness/compare/v0.45.0...v0.45.1) (2026-08-21)


### Bug Fixes

* forgive an embed timeout that drained backlog ([a25e1bc](https://github.com/lazynet/lazy-harness/commit/a25e1bc793255006c41188c1e7d7ff71f3b41931))

## [0.45.0](https://github.com/lazynet/lazy-harness/compare/v0.44.6...v0.45.0) (2026-08-19)


### Features

* name the metrics endpoint by environment variable ([#202](https://github.com/lazynet/lazy-harness/issues/202)) ([ab5e698](https://github.com/lazynet/lazy-harness/commit/ab5e6985280cb83630eca99007412ded65adf0bc))

## [0.44.6](https://github.com/lazynet/lazy-harness/compare/v0.44.5...v0.44.6) (2026-08-19)


### Bug Fixes

* keep only the leading label of the implicit identity hostname ([#200](https://github.com/lazynet/lazy-harness/issues/200)) ([d22751a](https://github.com/lazynet/lazy-harness/commit/d22751aaf3c78bcffa4ce050fc46f5f3859496cc))

## [0.44.5](https://github.com/lazynet/lazy-harness/compare/v0.44.4...v0.44.5) (2026-08-19)


### Bug Fixes

* resolve the real hostname for implicit metrics identity ([#198](https://github.com/lazynet/lazy-harness/issues/198)) ([cba0959](https://github.com/lazynet/lazy-harness/commit/cba09594d08de06942d838a77f7bc07915f62515))

## [0.44.4](https://github.com/lazynet/lazy-harness/compare/v0.44.3...v0.44.4) (2026-08-19)


### Bug Fixes

* merge qmd context blocks whatever scalar style they use ([#196](https://github.com/lazynet/lazy-harness/issues/196)) ([82c788b](https://github.com/lazynet/lazy-harness/commit/82c788bc6eb27ad77ff5e1790f5f036b19053cee))

## [0.44.3](https://github.com/lazynet/lazy-harness/compare/v0.44.2...v0.44.3) (2026-08-18)


### Bug Fixes

* parse the version out of --version instead of taking the last token ([#194](https://github.com/lazynet/lazy-harness/issues/194)) ([baf4b1e](https://github.com/lazynet/lazy-harness/commit/baf4b1e0a9cf0dcc1d0e58a2928cd6269d3824f7))

## [0.44.2](https://github.com/lazynet/lazy-harness/compare/v0.44.1...v0.44.2) (2026-08-18)


### Bug Fixes

* report the pin from config instead of the module constant ([#192](https://github.com/lazynet/lazy-harness/issues/192)) ([f72d725](https://github.com/lazynet/lazy-harness/commit/f72d725a2084e11dd3559927264a5859bfa2ddd6))

## [0.44.1](https://github.com/lazynet/lazy-harness/compare/v0.44.0...v0.44.1) (2026-08-18)


### Bug Fixes

* resolve url.insteadOf shorthands when keying a project ([#190](https://github.com/lazynet/lazy-harness/issues/190)) ([5bf2732](https://github.com/lazynet/lazy-harness/commit/5bf27324607007c0fe579c936c8b5ee4426cf345))

## [0.44.0](https://github.com/lazynet/lazy-harness/compare/v0.43.0...v0.44.0) (2026-08-18)


### Features

* replace cross-profile-check with a legacy memory detector ([#188](https://github.com/lazynet/lazy-harness/issues/188)) ([854c600](https://github.com/lazynet/lazy-harness/commit/854c600d6f2a1e475ac246fc91d071176cfc206f))


### Bug Fixes

* keep the engram cursor on the machine that owns the database ([#187](https://github.com/lazynet/lazy-harness/issues/187)) ([6fef6bc](https://github.com/lazynet/lazy-harness/commit/6fef6bcd5fce16721abfd5987049151e67c85c89))
* let a hook's exit code reach Claude Code ([#186](https://github.com/lazynet/lazy-harness/issues/186)) ([1f601d8](https://github.com/lazynet/lazy-harness/commit/1f601d8a1b776421a24047e4186759b9ddf19fc1))

## [0.43.0](https://github.com/lazynet/lazy-harness/compare/v0.42.1...v0.43.0) (2026-08-18)


### Features

* derive a project identity that survives moving between machines ([4666721](https://github.com/lazynet/lazy-harness/commit/46667216764f0c0b9af8d121e6add97eebf04108))
* migrate project memory to its identity-keyed home ([95ba3e5](https://github.com/lazynet/lazy-harness/commit/95ba3e5af8d1e15db70f904bea537b21732c2a9d))
* overlay per-profile secrets onto the launch environment ([9bdf498](https://github.com/lazynet/lazy-harness/commit/9bdf498371c8e078019c06227c291ec9d2e31f7f))
* resolve a project's memory directory from the knowledge store ([b76b710](https://github.com/lazynet/lazy-harness/commit/b76b710b9209e65e8f4b9111f8c0321f7a8b9ff0))


### Bug Fixes

* read a git config the way git writes it, not the way configparser expects ([871a74a](https://github.com/lazynet/lazy-harness/commit/871a74a8b808169e580cd948176cae4fe7f207d2))
* repair the hook launcher and deploy stable hook commands ([87f3b8b](https://github.com/lazynet/lazy-harness/commit/87f3b8b97aed44ba094eaaf766cfebcb2ca5ec80))
* resolve the memory CLI's project directory the way the hooks do ([42962c9](https://github.com/lazynet/lazy-harness/commit/42962c9747d8fd299b363baaddd27911f4ec4be2))
* use the channels the compact events actually provide ([7e3d22f](https://github.com/lazynet/lazy-harness/commit/7e3d22fa7addb17b4c9b1a384e5d895b0fe71274))


### Refactors

* read memory from both locations while machines migrate ([37847c0](https://github.com/lazynet/lazy-harness/commit/37847c09189e2fed6572a0e9a78f754960deccdc))
* route every hook's memory directory through one resolver ([c152cc4](https://github.com/lazynet/lazy-harness/commit/c152cc43bfdd4916bdc5d58b22d8926f4cca84cd))


### Documentation

* close the linux parity spec against what shipped ([23ae7e2](https://github.com/lazynet/lazy-harness/commit/23ae7e21ec063ac7d9655bfd7c6cf878d226bf86))

## [0.42.1](https://github.com/lazynet/lazy-harness/compare/v0.42.0...v0.42.1) (2026-08-18)


### Bug Fixes

* keep the config section in doctor and migrate hints ([#183](https://github.com/lazynet/lazy-harness/issues/183)) ([a02abb7](https://github.com/lazynet/lazy-harness/commit/a02abb7ccc444027b57898186e35f4950b14b994))


### Refactors

* one capability registry for everything that can be turned on ([#184](https://github.com/lazynet/lazy-harness/issues/184)) ([2968cca](https://github.com/lazynet/lazy-harness/commit/2968ccafd714add3fa74694e6f203faec2a8d6de))
* return renderables from the status views instead of printing ([#181](https://github.com/lazynet/lazy-harness/issues/181)) ([a954afc](https://github.com/lazynet/lazy-harness/commit/a954afcc03c5cc1af4182069c8241da2c38128e8))

## [0.42.0](https://github.com/lazynet/lazy-harness/compare/v0.41.1...v0.42.0) (2026-08-17)


### Features

* detect scheduled jobs installed by a superseded generator ([#179](https://github.com/lazynet/lazy-harness/issues/179)) ([063a409](https://github.com/lazynet/lazy-harness/commit/063a409feb665bf53675f8a0c41bf2f014082abe))

## [0.41.1](https://github.com/lazynet/lazy-harness/compare/v0.41.0...v0.41.1) (2026-08-17)


### Bug Fixes

* build a scheduled job's PATH from the platform, not the environment ([#176](https://github.com/lazynet/lazy-harness/issues/176)) ([83d1ca5](https://github.com/lazynet/lazy-harness/commit/83d1ca5fe65f98585a7d6d00bb282a51e22833f0))
* stop rich from deleting section names in CLI messages ([#177](https://github.com/lazynet/lazy-harness/issues/177)) ([69166a7](https://github.com/lazynet/lazy-harness/commit/69166a7ffbd15cce160a85a9a22b7dee9af686ca))

## [0.41.0](https://github.com/lazynet/lazy-harness/compare/v0.40.2...v0.41.0) (2026-08-17)


### Features

* implement the systemd and cron scheduler backends ([#174](https://github.com/lazynet/lazy-harness/issues/174)) ([fa1fc1b](https://github.com/lazynet/lazy-harness/commit/fa1fc1bae4d93ad2c61e604e91e6c0ee0c22de97))

## [0.40.2](https://github.com/lazynet/lazy-harness/compare/v0.40.1...v0.40.2) (2026-08-17)


### Bug Fixes

* preserve comments, mode and formatting in the config wizards ([#171](https://github.com/lazynet/lazy-harness/issues/171)) ([6b24cc7](https://github.com/lazynet/lazy-harness/commit/6b24cc7e4bfc5a51bc3068d1ffd511e964a9c1f1))
* report scheduler job state honestly and move discovery behind the backend ([#172](https://github.com/lazynet/lazy-harness/issues/172)) ([ee2546e](https://github.com/lazynet/lazy-harness/commit/ee2546e78f85a8bb5203cae2a6ddaeb2de41b62f))


### Documentation

* specs and plans for the Linux parity, capability registry and TUI refactors ([#166](https://github.com/lazynet/lazy-harness/issues/166)) ([c900396](https://github.com/lazynet/lazy-harness/commit/c90039664bb5fc30ec394bbb2a95a25798f7f6de))

## [0.40.1](https://github.com/lazynet/lazy-harness/compare/v0.40.0...v0.40.1) (2026-08-17)


### Bug Fixes

* install launchd jobs on their declared schedule ([#168](https://github.com/lazynet/lazy-harness/issues/168)) ([cb52048](https://github.com/lazynet/lazy-harness/commit/cb52048582be8db5c0653777a57834c75370fb77))

## [0.40.0](https://github.com/lazynet/lazy-harness/compare/v0.39.0...v0.40.0) (2026-08-17)


### Features

* make config writes non-destructive and add a round-trip selftest check ([#167](https://github.com/lazynet/lazy-harness/issues/167)) ([56429ad](https://github.com/lazynet/lazy-harness/commit/56429ad2976250d7662816647aceef5e6c59499e))

## [0.39.0](https://github.com/lazynet/lazy-harness/compare/v0.38.1...v0.39.0) (2026-08-17)


### Features

* **context-inject:** inject a repo map for sessions inside a declared scope ([#164](https://github.com/lazynet/lazy-harness/issues/164)) ([e92a32a](https://github.com/lazynet/lazy-harness/commit/e92a32a0e2ad5d4d92584c2d54d44fb8ef490d38))

## [0.38.1](https://github.com/lazynet/lazy-harness/compare/v0.38.0...v0.38.1) (2026-08-16)


### Bug Fixes

* canonicalise loop-event attribution and verify it against the shipped hooks ([#163](https://github.com/lazynet/lazy-harness/issues/163)) ([5157a87](https://github.com/lazynet/lazy-harness/commit/5157a8703b4fb40084110392013b89228b1487b6))


### Documentation

* add verification gates drained from the loop-engineering session ([#161](https://github.com/lazynet/lazy-harness/issues/161)) ([de3c518](https://github.com/lazynet/lazy-harness/commit/de3c51829bbc48da9977ff3d71cf0c645624221b))

## [0.38.0](https://github.com/lazynet/lazy-harness/compare/v0.37.0...v0.38.0) (2026-08-16)


### Features

* instrument loop events and add opt-in goal-tracking hook ([#160](https://github.com/lazynet/lazy-harness/issues/160)) ([2eab6cc](https://github.com/lazynet/lazy-harness/commit/2eab6cc73cfba32764e2a4c3b6ce55ec3737580b))


### Documentation

* merge drained compound-loop proposals into verification gates ([#159](https://github.com/lazynet/lazy-harness/issues/159)) ([c530d01](https://github.com/lazynet/lazy-harness/commit/c530d01948dfcf99e62f880f2cc2e219aa8924ae))
* **specs:** add cross-repo delegation phase to loop engineering design ([8e4d8db](https://github.com/lazynet/lazy-harness/commit/8e4d8db2ce41981fc3ce7d8a73efbe1c5980ec3d))
* **specs:** add delegate isolation, return policy and rotation ([7bed461](https://github.com/lazynet/lazy-harness/commit/7bed46153288d0d29d5cf3e4214b4f96ba10d170))
* **specs:** add delegate pane lifecycle rules ([81ed163](https://github.com/lazynet/lazy-harness/commit/81ed1635472aca9c44ae3ff07dc967b02db0d93c))
* **specs:** add loop engineering design ([77e7cdb](https://github.com/lazynet/lazy-harness/commit/77e7cdb8c9bb723100d5509b3ad8505c3e21f205))
* **specs:** add loop engineering implementation plan for phases 0-1 ([eed42f3](https://github.com/lazynet/lazy-harness/commit/eed42f3c117d7c45c5bf313f937371c71de5f4f6))

## [0.37.0](https://github.com/lazynet/lazy-harness/compare/v0.36.1...v0.37.0) (2026-08-15)


### Documentation

* restore the features omitted from the 0.36.1 changelog ([#156](https://github.com/lazynet/lazy-harness/issues/156)) ([b243aaa](https://github.com/lazynet/lazy-harness/commit/b243aaac6f49cde5491d76c1e11f3f41ec888c15))

## [0.36.1](https://github.com/lazynet/lazy-harness/compare/v0.36.0...v0.36.1) (2026-08-15)


### Features

* sample the herdr context gauge mid-turn on `PostToolUse`, throttled per pane ([#154](https://github.com/lazynet/lazy-harness/issues/154)) ([6d9d662](https://github.com/lazynet/lazy-harness/commit/6d9d6626f9496cb5375f054ebbc554d3031b69b3))
* accept per-event matchers in the builtin hook registry ([#154](https://github.com/lazynet/lazy-harness/issues/154)) ([6d9d662](https://github.com/lazynet/lazy-harness/commit/6d9d6626f9496cb5375f054ebbc554d3031b69b3))


### Bug Fixes

* give the herdr context gauge a lifecycle and a mid-turn sample ([#154](https://github.com/lazynet/lazy-harness/issues/154)) ([6d9d662](https://github.com/lazynet/lazy-harness/commit/6d9d6626f9496cb5375f054ebbc554d3031b69b3))

## [0.36.0](https://github.com/lazynet/lazy-harness/compare/v0.35.0...v0.36.0) (2026-08-14)


### Features

* own third-party hooks in config instead of overwriting them ([#152](https://github.com/lazynet/lazy-harness/issues/152)) ([d0f8289](https://github.com/lazynet/lazy-harness/commit/d0f8289dd96cda510a37697d43c48bfb5590d796)), closes [#150](https://github.com/lazynet/lazy-harness/issues/150) [#151](https://github.com/lazynet/lazy-harness/issues/151)

## [0.35.0](https://github.com/lazynet/lazy-harness/compare/v0.34.0...v0.35.0) (2026-08-14)


### Features

* add herdr-context-gauge hook to surface worker context size ([#148](https://github.com/lazynet/lazy-harness/issues/148)) ([aa00b99](https://github.com/lazynet/lazy-harness/commit/aa00b99aaae1a9940f1f657488eb7b641fb074af))

## [0.34.0](https://github.com/lazynet/lazy-harness/compare/v0.33.4...v0.34.0) (2026-08-13)


### Features

* add post-tool-use-ansible-lint hook ([#146](https://github.com/lazynet/lazy-harness/issues/146)) ([64db18c](https://github.com/lazynet/lazy-harness/commit/64db18c3d989e3d83cebf931760247381927c491))


### Bug Fixes

* harden post_tool_use_format hook against non-dict tool_input and OSError ([#147](https://github.com/lazynet/lazy-harness/issues/147)) ([f10e5b3](https://github.com/lazynet/lazy-harness/commit/f10e5b39e1c5afc076f346f77a34251670ba5f9d))


### Documentation

* **specs:** add agent surface adoption design ([433dbaa](https://github.com/lazynet/lazy-harness/commit/433dbaa5304c3e7ccd941124af347f03c873fc11))
* **specs:** add agent surface adoption implementation plan ([3b87be7](https://github.com/lazynet/lazy-harness/commit/3b87be7162e4bbc11d030aec4937cb2940eb2276))
* **specs:** correct session counts for compound-loop sidecars ([fbc366b](https://github.com/lazynet/lazy-harness/commit/fbc366b091b7b9ea2e55c79baefe89860c61fc9c))
* **specs:** triage the 49 unused skills across the estate ([0ded7e0](https://github.com/lazynet/lazy-harness/commit/0ded7e098c9214047d11202c6e310ae6f5fa22c8))
* **specs:** widen agent surface audit to 18 repos ([19f1b70](https://github.com/lazynet/lazy-harness/commit/19f1b70db447c9a09df4dc9baf464216e6d51866))

## [0.33.4](https://github.com/lazynet/lazy-harness/compare/v0.33.3...v0.33.4) (2026-08-13)


### Bug Fixes

* **cli:** resolve project memory dir from the main checkout ([#144](https://github.com/lazynet/lazy-harness/issues/144)) ([c5aa954](https://github.com/lazynet/lazy-harness/commit/c5aa9542a817f5006aad50788cb9cc7163c616c6))
* **doctor:** report MEMORY.md byte size alongside line count ([#142](https://github.com/lazynet/lazy-harness/issues/142)) ([f32ed74](https://github.com/lazynet/lazy-harness/commit/f32ed74912ef2a5ff7b4b7046b08ecd5cecd4dca))

## [0.33.3](https://github.com/lazynet/lazy-harness/compare/v0.33.2...v0.33.3) (2026-08-13)


### Bug Fixes

* **hooks:** warn on MEMORY.md byte size, not just line count ([#140](https://github.com/lazynet/lazy-harness/issues/140)) ([b1e604a](https://github.com/lazynet/lazy-harness/commit/b1e604af4f94d0dd7d353a6534c7255e27e3914b))

## [0.33.2](https://github.com/lazynet/lazy-harness/compare/v0.33.1...v0.33.2) (2026-08-13)


### Bug Fixes

* stop the .env rule from blocking greps for process.env ([#138](https://github.com/lazynet/lazy-harness/issues/138)) ([6ebb2f8](https://github.com/lazynet/lazy-harness/commit/6ebb2f8fb6d5ec0a63d149575c3dcfbd6abe5551))

## [0.33.1](https://github.com/lazynet/lazy-harness/compare/v0.33.0...v0.33.1) (2026-08-12)


### Bug Fixes

* stop warning about the &lt;synthetic&gt; model placeholder ([#136](https://github.com/lazynet/lazy-harness/issues/136)) ([0ce1b48](https://github.com/lazynet/lazy-harness/commit/0ce1b48785ab5dd01f13e64c8c3044915e4123e6))

## [0.33.0](https://github.com/lazynet/lazy-harness/compare/v0.32.0...v0.33.0) (2026-08-12)


### Features

* compose token/cost breakdowns by profile, period and model ([#134](https://github.com/lazynet/lazy-harness/issues/134)) ([fe74c52](https://github.com/lazynet/lazy-harness/commit/fe74c524196fafe01c2a6399be67fb688abaa152))

## [0.32.0](https://github.com/lazynet/lazy-harness/compare/v0.31.0...v0.32.0) (2026-08-12)


### Features

* add lh knowledge graph to keep code graphs fresh ([#132](https://github.com/lazynet/lazy-harness/issues/132)) ([987da98](https://github.com/lazynet/lazy-harness/commit/987da987c8c36ac6c1df07f26dbc48a7636f8f2a))

## [0.31.0](https://github.com/lazynet/lazy-harness/compare/v0.30.0...v0.31.0) (2026-08-12)


### Features

* warn before an unbounded read of a large file ([#129](https://github.com/lazynet/lazy-harness/issues/129)) ([c256666](https://github.com/lazynet/lazy-harness/commit/c256666d28379d1292d2551efe2b84d38fc481c7))


### Bug Fixes

* anchor distilled memory to the main working tree ([#128](https://github.com/lazynet/lazy-harness/issues/128)) ([96b485f](https://github.com/lazynet/lazy-harness/commit/96b485f414b3279e12fd319086ac2164267e1b67))
* keep the code-structure summary out of the truncation cliff ([#130](https://github.com/lazynet/lazy-harness/issues/130)) ([7e36f72](https://github.com/lazynet/lazy-harness/commit/7e36f7262f914a5d81a399a4e763006d0ccf12ba))
* make lh metrics status report the local sink ([#125](https://github.com/lazynet/lazy-harness/issues/125)) ([12ea676](https://github.com/lazynet/lazy-harness/commit/12ea676ea3de97b6f9a8cec0dcffa9edc2e64216))


### Documentation

* merge accepted compound-loop proposals into the governance surface ([#131](https://github.com/lazynet/lazy-harness/issues/131)) ([5e23b60](https://github.com/lazynet/lazy-harness/commit/5e23b60c1a29b2e4f619dccbc915a7e7f65cdc63))

## [0.30.0](https://github.com/lazynet/lazy-harness/compare/v0.26.0...v0.30.0) (2026-08-12)


### ⚠ BREAKING CHANGES

* replace knowledge.path with a marker-described knowledge store root

### Features

* add knowledge store marker with strict validation ([8c99c21](https://github.com/lazynet/lazy-harness/commit/8c99c21c45396b51b7efe995e5c46fd9cbcedad1))
* add knowledge store push cycle ([1a8cf8a](https://github.com/lazynet/lazy-harness/commit/1a8cf8afff6f212f2b1520f28e5e7306820def2f))
* add lh knowledge init, path and push ([5aee648](https://github.com/lazynet/lazy-harness/commit/5aee6481f6a44faa15521c330c55ac6a22abd646))
* migrate knowledge config to the root shape ([c260531](https://github.com/lazynet/lazy-harness/commit/c2605311f17753b34b57b44beea6a28fb3067959))
* replace knowledge.path with a marker-described knowledge store root ([811354f](https://github.com/lazynet/lazy-harness/commit/811354f10f46be896a6a824545c58775cec5c8d6))
* suffix learning filenames with the origin host ([652705f](https://github.com/lazynet/lazy-harness/commit/652705fd65dee5a11852cc036ec7fee771ea7311))


### Bug Fixes

* make lh init write a loadable config and a marked store ([ace4c4a](https://github.com/lazynet/lazy-harness/commit/ace4c4aececdc1edfc89aedec6c857b7d766b210))


### Refactors

* name the learning month bucket for what it is ([957fef8](https://github.com/lazynet/lazy-harness/commit/957fef88ea7d677b636eb1ce8286ecd586da840b))


### Documentation

* describe the knowledge store and its CLI ([76fcb97](https://github.com/lazynet/lazy-harness/commit/76fcb97bdf9f77c26f5076c8278b7f94501f1441))
* **specs:** add knowledge store extraction design ([a99514a](https://github.com/lazynet/lazy-harness/commit/a99514a013901665e8fd345a1fe0b05245c9e2a2))
* **specs:** add knowledge store extraction implementation plan ([8f155a6](https://github.com/lazynet/lazy-harness/commit/8f155a6f4ae3ac028cedb2c4fe7b65748c0f55e8))


### CI

* keep release-please on 0.x until 1.0 is declared ([#124](https://github.com/lazynet/lazy-harness/issues/124)) ([5f6322f](https://github.com/lazynet/lazy-harness/commit/5f6322f81d8ca466f7c95060323b112f0bc52da4))

## [0.26.0](https://github.com/lazynet/lazy-harness/compare/v0.25.0...v0.26.0) (2026-08-10)


### Features

* wire the Graphify MCP server and drop the phantom rebuild flag ([#121](https://github.com/lazynet/lazy-harness/issues/121)) ([038317d](https://github.com/lazynet/lazy-harness/commit/038317d564b8d73c09cadf9b42d700f41922e292))


### Bug Fixes

* repair three harness failures that reported success ([#120](https://github.com/lazynet/lazy-harness/issues/120)) ([e439167](https://github.com/lazynet/lazy-harness/commit/e439167c59787c85753c583f732b722bc75f1382))


### Documentation

* **adrs:** annotate ADR-013 with its partial implementation state ([62f150f](https://github.com/lazynet/lazy-harness/commit/62f150f9631c3b202e8f51c57bd5c1ab00a4d92b))

## [0.25.0](https://github.com/lazynet/lazy-harness/compare/v0.24.3...v0.25.0) (2026-08-08)


### Features

* add coherence-audit slash command for semantic spec drift ([259075f](https://github.com/lazynet/lazy-harness/commit/259075fda497c430b6e67caab65851ef41623f83))


### Bug Fixes

* add timeout to engram save subprocess call ([35be7d6](https://github.com/lazynet/lazy-harness/commit/35be7d6f6dd5e35cdbe29e8568b5ee0518133ff7))
* fail loudly on unimplemented scheduler backends ([735b19b](https://github.com/lazynet/lazy-harness/commit/735b19b8a0d88d29911d527bbd6d69e66eb3169e))
* **hooks:** sync CLAUDE.md segments when no config.toml exists ([e3dfe0d](https://github.com/lazynet/lazy-harness/commit/e3dfe0dda2dd88dbe3db2c62c499ace18de93cdc))
* make metrics outbox claim atomic with WAL and BEGIN IMMEDIATE ([08365e5](https://github.com/lazynet/lazy-harness/commit/08365e5bbf776353af1dc6549dbefc740fb11585))
* parse slim_handoff_enabled from compound_loop config ([cbf884a](https://github.com/lazynet/lazy-harness/commit/cbf884ac202c6c9092075c34e58f292b42fe7d13))
* roll back the outbox claim transaction on failure ([63accbd](https://github.com/lazynet/lazy-harness/commit/63accbd16b402344f2f05eba655d10204f80f038))


### Documentation

* correct the scheduler passage in the CLI reference ([fc6b139](https://github.com/lazynet/lazy-harness/commit/fc6b13964fab5d6073dc23c6a44814d5b04df155))
* document compound_loop.slim_handoff_enabled ([e5db3d3](https://github.com/lazynet/lazy-harness/commit/e5db3d35d68cf3c48cfb109e0edb21605af58908))
* **getting-started:** fix drifted lh profile/scheduler subcommands ([09e2f08](https://github.com/lazynet/lazy-harness/commit/09e2f08e4b6a346a2e7571767b553476af6bcbdf))
* match Piece A spec to the shipped docs-wide CLI coherence scan ([e7494f1](https://github.com/lazynet/lazy-harness/commit/e7494f1bac8c7ec8af96403b4026ac5493a87a6b))
* **reference:** fix internally-contradictory hooks example in config.md ([363f68b](https://github.com/lazynet/lazy-harness/commit/363f68b501f9b38977aa94a303b0b75d193178ea))
* **specs:** add coherence-audit design ([913aa9f](https://github.com/lazynet/lazy-harness/commit/913aa9fbe78d677feda433ee2ba3c16dad6865e1))
* state that only the launchd scheduler backend installs jobs ([25eb0dc](https://github.com/lazynet/lazy-harness/commit/25eb0dc8b75316065d2d8c24bb8ce5b76ade31fd))
* use the real ADR status form in the coherence-audit command ([b6b7578](https://github.com/lazynet/lazy-harness/commit/b6b7578796bd3b368fe35efeb16cf9f9e3c3fc42))

## [0.24.3](https://github.com/lazynet/lazy-harness/compare/v0.24.2...v0.24.3) (2026-08-08)


### Bug Fixes

* require both recursion and force flags in rm block rule ([#113](https://github.com/lazynet/lazy-harness/issues/113)) ([dee487d](https://github.com/lazynet/lazy-harness/commit/dee487dfe8693f722311fc1199b493b975425966))

## [0.24.2](https://github.com/lazynet/lazy-harness/compare/v0.24.1...v0.24.2) (2026-07-29)


### Bug Fixes

* add claude-opus-5 to default pricing table ([#111](https://github.com/lazynet/lazy-harness/issues/111)) ([ba15411](https://github.com/lazynet/lazy-harness/commit/ba1541119cfa5895e6800a0521264a1803bf5a03))

## [0.24.1](https://github.com/lazynet/lazy-harness/compare/v0.24.0...v0.24.1) (2026-07-14)


### Bug Fixes

* preserve agent process name across argv0 and Linux comm ([#107](https://github.com/lazynet/lazy-harness/issues/107)) ([9cb7d0f](https://github.com/lazynet/lazy-harness/commit/9cb7d0f11903e7c2233a1ea428cd8439be839384))


### Documentation

* **specs:** add ADR-034 OKF knowledge producer proposal ([#105](https://github.com/lazynet/lazy-harness/issues/105)) ([c812643](https://github.com/lazynet/lazy-harness/commit/c812643e35fd4fdf0e69ab93acc4cc8e84e4d2bf))

## [0.24.0](https://github.com/lazynet/lazy-harness/compare/v0.23.1...v0.24.0) (2026-07-02)


### Features

* add claude-sonnet-5 to default pricing ([#103](https://github.com/lazynet/lazy-harness/issues/103)) ([8100774](https://github.com/lazynet/lazy-harness/commit/810077471fa51f9a0c5bcb9a27b6deb30596accf))

## [0.23.1](https://github.com/lazynet/lazy-harness/compare/v0.23.0...v0.23.1) (2026-06-20)


### Bug Fixes

* recognize literal scalar context blocks in qmd context-gen ([#101](https://github.com/lazynet/lazy-harness/issues/101)) ([d5ad572](https://github.com/lazynet/lazy-harness/commit/d5ad572b7f57cc8265e8b828ebc73983d26b5084))

## [0.23.0](https://github.com/lazynet/lazy-harness/compare/v0.22.1...v0.23.0) (2026-06-11)


### Features

* claude-md proposals lifecycle (accept/reject with immunity registry) ([#99](https://github.com/lazynet/lazy-harness/issues/99)) ([c1b4344](https://github.com/lazynet/lazy-harness/commit/c1b4344aab647b0eac16c0550c3122573617425f))
* failure promotion and memory hygiene checks ([#100](https://github.com/lazynet/lazy-harness/issues/100)) ([a90b43c](https://github.com/lazynet/lazy-harness/commit/a90b43c0b29046de873a682be3ca7aab147133d2))
* LLM backend abstraction (ADR-033) ([#97](https://github.com/lazynet/lazy-harness/issues/97)) ([9f2119b](https://github.com/lazynet/lazy-harness/commit/9f2119b48ae4ea241459623492e646ecb0682215))
* surface pending claude-md proposals despite context budget ([#98](https://github.com/lazynet/lazy-harness/issues/98)) ([a831ec4](https://github.com/lazynet/lazy-harness/commit/a831ec42f7f583c929dc74f87522c2ce36239132))


### Bug Fixes

* add claude-fable-5 to pricing table ([#94](https://github.com/lazynet/lazy-harness/issues/94)) ([7d611ad](https://github.com/lazynet/lazy-harness/commit/7d611ad6d5f44c22f68be6292898c9618bfce3b2))


### Refactors

* close ADR-032 agent-adapter leaks (L3/L4) ([#96](https://github.com/lazynet/lazy-harness/issues/96)) ([cab4ca2](https://github.com/lazynet/lazy-harness/commit/cab4ca26590fafe7a3b8091b5f67b1035e2e4b85))


### Documentation

* add docs-coherence and persistence-verification rules ([#93](https://github.com/lazynet/lazy-harness/issues/93)) ([5f48cf6](https://github.com/lazynet/lazy-harness/commit/5f48cf62197233c145f2700e4f2b5f81919a2d75))
* **specs:** add 2026-06-11 adequacy plan with execution log ([5e9a2fc](https://github.com/lazynet/lazy-harness/commit/5e9a2fc9d9089351e8cb15e75cda838dc5a4c371))

## [0.22.1](https://github.com/lazynet/lazy-harness/compare/v0.22.0...v0.22.1) (2026-06-02)


### Bug Fixes

* accumulate metrics across transcript retention ([#91](https://github.com/lazynet/lazy-harness/issues/91)) ([cbb1fff](https://github.com/lazynet/lazy-harness/commit/cbb1fffa4663df4717c5a7b0c2431c5818bbcd2d))
* add claude-opus-4-8 to pricing table ([#90](https://github.com/lazynet/lazy-harness/issues/90)) ([d4532f7](https://github.com/lazynet/lazy-harness/commit/d4532f75174dd08981c360bf9e59541bed6af5c0))

## [0.22.0](https://github.com/lazynet/lazy-harness/compare/v0.21.0...v0.22.0) (2026-05-29)


### Features

* close agent adapter protocol gaps (ADR-032) ([#88](https://github.com/lazynet/lazy-harness/issues/88)) ([f29460b](https://github.com/lazynet/lazy-harness/commit/f29460b4284ade49525e157d119f396c2cef6203))

## [0.21.0](https://github.com/lazynet/lazy-harness/compare/v0.20.0...v0.21.0) (2026-05-21)


### Features

* capture insights deterministically in compound-loop ([#86](https://github.com/lazynet/lazy-harness/issues/86)) ([9a5e9a3](https://github.com/lazynet/lazy-harness/commit/9a5e9a3be9d409b5307cf859bcb17e20d5a023f0))
* default hooks merge layer in lh deploy ([#87](https://github.com/lazynet/lazy-harness/issues/87)) ([0dc4259](https://github.com/lazynet/lazy-harness/commit/0dc425968ce8d7c3f87d1e66454daa392daaf2db))


### Documentation

* align cli/hooks/memory references with 0.20.0 features ([57efe48](https://github.com/lazynet/lazy-harness/commit/57efe48dee5d942c5b4ff09a58d9964a0bf7be8a))

## [0.20.0](https://github.com/lazynet/lazy-harness/compare/v0.19.0...v0.20.0) (2026-05-20)


### Features

* compound-loop emits claude-md proposals ([#82](https://github.com/lazynet/lazy-harness/issues/82)) ([cdfe8bd](https://github.com/lazynet/lazy-harness/commit/cdfe8bde7822e48c3b4d22eab75e194e9f5679af))
* context_inject surfaces claude-md proposals ([#83](https://github.com/lazynet/lazy-harness/issues/83)) ([c0f0519](https://github.com/lazynet/lazy-harness/commit/c0f0519b82ef8e1f8a7516263c53a80399976b46))
* tail decisions/failures jsonl in PreCompact summary ([#81](https://github.com/lazynet/lazy-harness/issues/81)) ([4b9a4f5](https://github.com/lazynet/lazy-harness/commit/4b9a4f55d63e07a86b282e2108de388fc03073b5))

## [0.19.0](https://github.com/lazynet/lazy-harness/compare/v0.18.0...v0.19.0) (2026-05-05)


### Features

* lh profile sync-claude-md + auto-sync hook ([#76](https://github.com/lazynet/lazy-harness/issues/76)) ([d6e0b3b](https://github.com/lazynet/lazy-harness/commit/d6e0b3b0b74af1c0fe228d1b9a8874e20c339945))

## [0.18.0](https://github.com/lazynet/lazy-harness/compare/v0.17.1...v0.18.0) (2026-05-05)


### Features

* graphify integration in context_inject (G4) ([#71](https://github.com/lazynet/lazy-harness/issues/71)) ([b585a10](https://github.com/lazynet/lazy-harness/commit/b585a109f9f1cc74637a43f831abe00fe4b56517))
* lh memory consolidate command (G2 consolidator) ([#73](https://github.com/lazynet/lazy-harness/issues/73)) ([504b075](https://github.com/lazynet/lazy-harness/commit/504b0759cb85a1e330000ce9aea3f3bd85512213))
* lh memory cross-profile-check command (G7) ([#72](https://github.com/lazynet/lazy-harness/issues/72)) ([9f84e17](https://github.com/lazynet/lazy-harness/commit/9f84e1780bb554c5c0a8c16123a6d97b512859d8))
* MEMORY.md size warning hook with per-script matcher (G2) ([#68](https://github.com/lazynet/lazy-harness/issues/68)) ([ef082ca](https://github.com/lazynet/lazy-harness/commit/ef082ca99f3e164e161a5b030377c300c8980b2c))
* slim_handoff fast-path when compound_loop gates block (G1) ([#69](https://github.com/lazynet/lazy-harness/issues/69)) ([1502019](https://github.com/lazynet/lazy-harness/commit/150201932b2a111c131bdd3455336d6880bc0991))
* surface dropped sections in context_inject truncation (G5) ([#67](https://github.com/lazynet/lazy-harness/issues/67)) ([5a0ab97](https://github.com/lazynet/lazy-harness/commit/5a0ab976a6b3460875d063878838987e0cf8af3a))
* surface QMD vault hits in context_inject (G3) ([#70](https://github.com/lazynet/lazy-harness/issues/70)) ([ded34be](https://github.com/lazynet/lazy-harness/commit/ded34be1bc52da9acda47926158029c415be9ce0))


### Documentation

* add ADR-030 memory stack glue layer (proposed) ([#65](https://github.com/lazynet/lazy-harness/issues/65)) ([607cfab](https://github.com/lazynet/lazy-harness/commit/607cfab1702a0d5f2db63092e447f1a4a1292879))
* ADR-030 → accepted (all 7 components shipped) ([#75](https://github.com/lazynet/lazy-harness/issues/75)) ([cf518e3](https://github.com/lazynet/lazy-harness/commit/cf518e3eb84e4d168a0ace16006566ad36c43aaa))
* glue-layer paragraph in overview + ADR-027 annotation (G6) ([#74](https://github.com/lazynet/lazy-harness/issues/74)) ([3477061](https://github.com/lazynet/lazy-harness/commit/347706174bb7407f296eb38051f044a1d97735a5))

## [0.17.1](https://github.com/lazynet/lazy-harness/compare/v0.17.0...v0.17.1) (2026-05-04)


### Documentation

* **public:** expand coverage of security hooks, engram-persist, graphify, metrics sinks, and missing config sections ([e3cc60c](https://github.com/lazynet/lazy-harness/commit/e3cc60cd5bf56974ac32e7347e0ef8f55828c097))

## [0.17.0](https://github.com/lazynet/lazy-harness/compare/v0.16.0...v0.17.0) (2026-05-04)


### Features

* add engram-persist health block to lh doctor ([#62](https://github.com/lazynet/lazy-harness/issues/62)) ([adcb379](https://github.com/lazynet/lazy-harness/commit/adcb379d887f27506984a0527edc5b3b31a575e4))

## [0.16.0](https://github.com/lazynet/lazy-harness/compare/v0.15.4...v0.16.0) (2026-05-04)


### Features

* **hooks:** engram-persist deterministic Stop-time mirror ([#60](https://github.com/lazynet/lazy-harness/issues/60)) ([f907107](https://github.com/lazynet/lazy-harness/commit/f907107ac76d71dafb172c2e1a4ccd6fc84d9927))

## [0.15.4](https://github.com/lazynet/lazy-harness/compare/v0.15.3...v0.15.4) (2026-05-04)


### Documentation

* cover lh config wizards, doctor features section, and mcp deploy seam (ADRs 024-026) ([f8435c6](https://github.com/lazynet/lazy-harness/commit/f8435c6701dee7ba26d73b072fa65d9bcf699b31))
* fix qmd upstream url, broken backlog link, and personal paths in examples ([e19662f](https://github.com/lazynet/lazy-harness/commit/e19662f2c67ba2032904c4f9a7dee1bf28c34f99))
* rewrite memory model to canonical five-layer view (ADR-027) ([379034b](https://github.com/lazynet/lazy-harness/commit/379034b9aa20213c109c6ecf28a95beebb4883e4))

## [0.15.3](https://github.com/lazynet/lazy-harness/compare/v0.15.2...v0.15.3) (2026-05-04)


### Refactors

* **knowledge:** make session classify rules configurable (ADR-028) ([#58](https://github.com/lazynet/lazy-harness/issues/58)) ([e20e504](https://github.com/lazynet/lazy-harness/commit/e20e504dc71b1b3e8164778307534b033e0ac173))


### Documentation

* **readme:** describe full five-layer memory stack with engram, qmd, graphify ([0983355](https://github.com/lazynet/lazy-harness/commit/0983355d5d806d71317c5fe7357c3d5af4680e61))
* **readme:** fix qmd upstream url (tobi/qmd, not lazynet/qmd) ([3064897](https://github.com/lazynet/lazy-harness/commit/30648978babfd1c07fd665ea9a4f1e182987b4b4))
* **readme:** redesign for value-first structure and richer feature surface ([da2421e](https://github.com/lazynet/lazy-harness/commit/da2421ef0827c6f7171d9bfab083b4459969034c))

## [0.15.2](https://github.com/lazynet/lazy-harness/compare/v0.15.1...v0.15.2) (2026-05-04)


### Bug Fixes

* write MCP servers to .claude.json and remove graphify from MCP flow ([#55](https://github.com/lazynet/lazy-harness/issues/55)) ([b9f5c36](https://github.com/lazynet/lazy-harness/commit/b9f5c361e6c51fed47734214152f18049143cd48))

## [0.15.1](https://github.com/lazynet/lazy-harness/compare/v0.15.0...v0.15.1) (2026-05-03)


### Documentation

* ADR-027 memory stack overview (five-layer model) ([#52](https://github.com/lazynet/lazy-harness/issues/52)) ([02b81fd](https://github.com/lazynet/lazy-harness/commit/02b81fd2c136bc8f87afe8b1cbf79d85fc9f1a7e))

## [0.15.0](https://github.com/lazynet/lazy-harness/compare/v0.14.0...v0.15.0) (2026-05-03)


### Features

* lh config wizards for memory + knowledge (ADR-026, closes ADR-018) ([#50](https://github.com/lazynet/lazy-harness/issues/50)) ([ced21b0](https://github.com/lazynet/lazy-harness/commit/ced21b00d555c99fb8f67ed87a4554c733ae6106))

## [0.14.0](https://github.com/lazynet/lazy-harness/compare/v0.13.0...v0.14.0) (2026-05-03)


### Features

* lh doctor Features section for triple stack (ADR-025) ([#48](https://github.com/lazynet/lazy-harness/issues/48)) ([c6f8e29](https://github.com/lazynet/lazy-harness/commit/c6f8e294737894fe247f1ea7d29e6c86ad16410b))

## [0.13.0](https://github.com/lazynet/lazy-harness/compare/v0.12.0...v0.13.0) (2026-05-03)


### Features

* Graphify as optional code-structure index (ADR-023) ([#46](https://github.com/lazynet/lazy-harness/issues/46)) ([50460d1](https://github.com/lazynet/lazy-harness/commit/50460d1fd857ccfb80245ce555761bda44af82d8))

## [0.12.0](https://github.com/lazynet/lazy-harness/compare/v0.11.0...v0.12.0) (2026-05-03)


### Features

* Engram as optional episodic memory backend (ADR-022) ([#44](https://github.com/lazynet/lazy-harness/issues/44)) ([3bce0fb](https://github.com/lazynet/lazy-harness/commit/3bce0fb946c79c19c240aa0691fbe7797466658b))

## [0.11.0](https://github.com/lazynet/lazy-harness/compare/v0.10.1...v0.11.0) (2026-05-03)


### Features

* MCP server orchestration via lh deploy (ADR-024) ([#42](https://github.com/lazynet/lazy-harness/issues/42)) ([9140b99](https://github.com/lazynet/lazy-harness/commit/9140b99da8f09b40878aa7972eb9f64f7c393fca))

## [0.10.1](https://github.com/lazynet/lazy-harness/compare/v0.10.0...v0.10.1) (2026-05-03)


### Bug Fixes

* **compound-loop:** accept last-prompt as interactive session marker ([#40](https://github.com/lazynet/lazy-harness/issues/40)) ([dfd6b2e](https://github.com/lazynet/lazy-harness/commit/dfd6b2ee8d432b2aac288fdabf136b998c1a2530))

## [0.10.0](https://github.com/lazynet/lazy-harness/compare/v0.9.1...v0.10.0) (2026-05-03)


### Features

* async response grading via the compound-loop worker ([#38](https://github.com/lazynet/lazy-harness/issues/38)) ([5f16c40](https://github.com/lazynet/lazy-harness/commit/5f16c40c77bcc5898af93e870dfe94f2d2665486))

## [0.9.1](https://github.com/lazynet/lazy-harness/compare/v0.9.0...v0.9.1) (2026-04-26)


### Bug Fixes

* **monitoring:** add claude-opus-4-7 pricing and surface unknown models ([#36](https://github.com/lazynet/lazy-harness/issues/36)) ([606f4e1](https://github.com/lazynet/lazy-harness/commit/606f4e19b650d4257c6582a67b9bbe91260a1d4c))

## [0.9.0](https://github.com/lazynet/lazy-harness/compare/v0.8.3...v0.9.0) (2026-04-23)


### Features

* **hooks:** add post-compact built-in re-injecting pre-compact summary ([#34](https://github.com/lazynet/lazy-harness/issues/34)) ([64fff7e](https://github.com/lazynet/lazy-harness/commit/64fff7ede03054ce7dbc840390c9c3c4c0401849))


### Documentation

* **hooks:** document post-compact built-in ([a88dbe9](https://github.com/lazynet/lazy-harness/commit/a88dbe99f5417ea9df46a8099ab6412ac11333ff))

## [0.8.3](https://github.com/lazynet/lazy-harness/compare/v0.8.2...v0.8.3) (2026-04-20)


### Bug Fixes

* **release-please:** gate sync-lock on open release PR, not on action output ([#32](https://github.com/lazynet/lazy-harness/issues/32)) ([19f51c7](https://github.com/lazynet/lazy-harness/commit/19f51c7058d3639c152537d668c19aea7c2844d6))

## [0.8.2](https://github.com/lazynet/lazy-harness/compare/v0.8.1...v0.8.2) (2026-04-20)


### Documentation

* **workflow:** add documentation short-path policy ([#29](https://github.com/lazynet/lazy-harness/issues/29)) ([d4c8ad4](https://github.com/lazynet/lazy-harness/commit/d4c8ad4e9747a3fd03acc1e862d2ce8a0aa69222))

## [0.8.1](https://github.com/lazynet/lazy-harness/compare/v0.8.0...v0.8.1) (2026-04-17)


### Documentation

* **backlog:** add deploy hook-defaults merge item (Opción A) ([#27](https://github.com/lazynet/lazy-harness/issues/27)) ([c70dc19](https://github.com/lazynet/lazy-harness/commit/c70dc193f57634a0e1897588f6765736c77e98e3))

## [0.8.0](https://github.com/lazynet/lazy-harness/compare/v0.7.0...v0.8.0) (2026-04-17)


### Features

* security hooks cluster (PreToolUse blocker + PostToolUse ruff format) ([#25](https://github.com/lazynet/lazy-harness/issues/25)) ([c4d35b7](https://github.com/lazynet/lazy-harness/commit/c4d35b7315ca23bec49b999420ff25d67dba0f8c))


### Documentation

* **backlog:** refresh priorities + expand PreToolUse scope ([#24](https://github.com/lazynet/lazy-harness/issues/24)) ([b5b3835](https://github.com/lazynet/lazy-harness/commit/b5b38351c2a90addb15ac226f3db48aa4cd32392))

## [0.7.0](https://github.com/lazynet/lazy-harness/compare/v0.6.4...v0.7.0) (2026-04-16)


### Features

* force final compound-loop at session end ([#22](https://github.com/lazynet/lazy-harness/issues/22)) ([6f344fc](https://github.com/lazynet/lazy-harness/commit/6f344fcdfb76c72f2c5db60a760debb278db8c39))

## [0.6.4](https://github.com/lazynet/lazy-harness/compare/v0.6.3...v0.6.4) (2026-04-15)


### Bug Fixes

* restore green pre-commit gate on main ([#20](https://github.com/lazynet/lazy-harness/issues/20)) ([4a5b1f2](https://github.com/lazynet/lazy-harness/commit/4a5b1f25fe28f7e91c1696bdecba4e66c6bc5d4f))

## [0.6.3](https://github.com/lazynet/lazy-harness/compare/v0.6.2...v0.6.3) (2026-04-15)


### Bug Fixes

* harden cross-session handoff loop against stale data ([#18](https://github.com/lazynet/lazy-harness/issues/18)) ([22d7896](https://github.com/lazynet/lazy-harness/commit/22d7896b584c662a45b4a7eac32b1065e90bfef2))

## [0.6.2](https://github.com/lazynet/lazy-harness/compare/v0.6.1...v0.6.2) (2026-04-15)


### Documentation

* **community:** add LICENSE, CONTRIBUTING, and GitHub issue/PR templates ([#16](https://github.com/lazynet/lazy-harness/issues/16)) ([0ffa995](https://github.com/lazynet/lazy-harness/commit/0ffa99581d402714a8f26a0e628f947bf47aacca))

## [0.6.1](https://github.com/lazynet/lazy-harness/compare/v0.6.0...v0.6.1) (2026-04-15)


### Bug Fixes

* accept last-prompt as interactive marker in session export ([#15](https://github.com/lazynet/lazy-harness/issues/15)) ([0b9f2c6](https://github.com/lazynet/lazy-harness/commit/0b9f2c6df71b042dd070663cace7926dcf16b608))


### Documentation

* **adrs:** add structured Status field and audit index ([#11](https://github.com/lazynet/lazy-harness/issues/11)) ([92d8bb3](https://github.com/lazynet/lazy-harness/commit/92d8bb37fc76e9e8875002c5c043ff9d0b8eeabb))
* **governance:** segment CLAUDE.md into rules + workflow docs + slash commands ([#12](https://github.com/lazynet/lazy-harness/issues/12)) ([d6e9747](https://github.com/lazynet/lazy-harness/commit/d6e97473aef031ef8e557ee9471f76b7d6f7f942))
* **roadmap:** introduce public roadmap, move backlog internal, fix orphan spec ([#13](https://github.com/lazynet/lazy-harness/issues/13)) ([1d94243](https://github.com/lazynet/lazy-harness/commit/1d94243909b91ba8624fd470513161c2cd54f180))

## [0.6.0](https://github.com/lazynet/lazy-harness/compare/v0.5.1...v0.6.0) (2026-04-15)


### Features

* **metrics:** plugin system + metrics_sink vertical slice ([#8](https://github.com/lazynet/lazy-harness/issues/8)) ([474c826](https://github.com/lazynet/lazy-harness/commit/474c826196146c55021a3df67212cb304f25887b))


### Documentation

* **adrs:** add ADR-018 — feature discoverability via doctor + config ([#9](https://github.com/lazynet/lazy-harness/issues/9)) ([8278c6c](https://github.com/lazynet/lazy-harness/commit/8278c6c5aa43b0b9e5dc0f62c59d691bf1250f8b))

## [0.5.1](https://github.com/lazynet/lazy-harness/compare/v0.5.0...v0.5.1) (2026-04-13)


### Bug Fixes

* metrics session counter + per-profile breakdown ([#5](https://github.com/lazynet/lazy-harness/issues/5)) ([3242351](https://github.com/lazynet/lazy-harness/commit/32423510aa14a59940cca5569f296ee5acaaca27))

## [0.5.0](https://github.com/lazynet/lazy-harness/compare/v0.4.0...v0.5.0) (2026-04-13)


### Features

* add hooks config to Config dataclass ([fa28b66](https://github.com/lazynet/lazy-harness/commit/fa28b66c00fe73f074c7d7031ac8994ef06e4cbb))
* agent adapter protocol + Claude Code adapter ([5547cb9](https://github.com/lazynet/lazy-harness/commit/5547cb92ffb7794e1185ca738750efaa05633281))
* CLI skeleton with click (lh command) ([c21513d](https://github.com/lazynet/lazy-harness/commit/c21513da6ccb68f5063595a15c95a7c4198ea801))
* **cli:** lh migrate command with dry-run gate and rollback ([8cfb2e8](https://github.com/lazynet/lazy-harness/commit/8cfb2e8c2633419b68e1cf2469b20b1afbef88ab))
* **cli:** lh selftest command ([d8777d5](https://github.com/lazynet/lazy-harness/commit/d8777d5e23e993f657bfa22bb1a395d628c91431))
* cross-platform path resolution module ([1abc77a](https://github.com/lazynet/lazy-harness/commit/1abc77a860acbc86608c47dc7bc048f9422f6713))
* **hooks:** phase 3.5 — port hooks to builtins + lh hook CLI ([ff69d00](https://github.com/lazynet/lazy-harness/commit/ff69d0058977e67a21aa588f0e50ee6f93fc60d5))
* **init:** existing-setup detection guard ([7947f33](https://github.com/lazynet/lazy-harness/commit/7947f333dacf7ff502f3de620c3afc269e898eec))
* initial repo scaffold with pyproject.toml ([3043ef8](https://github.com/lazynet/lazy-harness/commit/3043ef8dec8215174f85b927ac900434fecd25d4))
* **init:** lh init wizard with existing-setup guard ([8256ac9](https://github.com/lazynet/lazy-harness/commit/8256ac9b3ca3d5e33dd19cbc59075d526159a0f4))
* **init:** wizard answers and config generation ([f77a4eb](https://github.com/lazynet/lazy-harness/commit/f77a4eb2d515afdea50f860cfedb2ed12f152209))
* **knowledge:** port qmd-context-gen + scheduler jobs + logfile rotation ([4bffbf9](https://github.com/lazynet/lazy-harness/commit/4bffbf92b17de2214ec5712250d0ffad14c88872))
* lh deploy with profile symlinks ([933cb6c](https://github.com/lazynet/lazy-harness/commit/933cb6c2b88ef8af65e2f83915757715f21608b5))
* lh doctor health check ([51b1ea5](https://github.com/lazynet/lazy-harness/commit/51b1ea56960c1f9c5301eabe5a4ec55ff85eedb5))
* lh init wizard (interactive + non-interactive) ([140b8ea](https://github.com/lazynet/lazy-harness/commit/140b8eaad903680f88153f3fd3b6277d60ee86b0))
* lh metrics ingest with mtime-skip upsert pipeline ([#1](https://github.com/lazynet/lazy-harness/issues/1)) ([18e4f13](https://github.com/lazynet/lazy-harness/commit/18e4f139224db43d634dedf3d2ad4cd968d47c1d))
* lh profile list/add/remove ([959528e](https://github.com/lazynet/lazy-harness/commit/959528ea2c66817249f26294ce506741f19e06a1))
* **migrate:** add DetectedState dataclasses ([389429c](https://github.com/lazynet/lazy-harness/commit/389429c3407719a2c23bd2eab479cb65cf06a74b))
* **migrate:** backup step ([fde3cbb](https://github.com/lazynet/lazy-harness/commit/fde3cbb539668f18e2cc3887a5dc9218196c8773))
* **migrate:** config generation step ([6b27324](https://github.com/lazynet/lazy-harness/commit/6b2732472a744b332819658123b82e4401e96e7e))
* **migrate:** detect deployed scripts, launch agents, and qmd ([ffdbff8](https://github.com/lazynet/lazy-harness/commit/ffdbff845f3ec2fae6ef08e05d214840d0b9fba4))
* **migrate:** detect lazy-claudecode multi-profile setup ([8255a0e](https://github.com/lazynet/lazy-harness/commit/8255a0eb3ff34a0bde2f94cc2fca59d54c21f867))
* **migrate:** detect vanilla Claude Code setup ([b88cb89](https://github.com/lazynet/lazy-harness/commit/b88cb893de7da545c0bd64d548af90def226cb0d))
* **migrate:** dry-run gate with TTL marker ([1bd1c9e](https://github.com/lazynet/lazy-harness/commit/1bd1c9e45b922e17e821260f5820b1b74819605c))
* **migrate:** executor with rollback log ([72aecc5](https://github.com/lazynet/lazy-harness/commit/72aecc589f81d937620d80a1bcc6110c2eb71ef8))
* **migrate:** flatten lazy-claudecode symlinks in profile dirs ([2fd6dc8](https://github.com/lazynet/lazy-harness/commit/2fd6dc805bc9e2f62ebadf2eb33ebac15aa55051))
* **migrate:** MigrationPlan and Step protocol ([a439e80](https://github.com/lazynet/lazy-harness/commit/a439e8003913c579c0e248c8aeee6acaee8445c7))
* **migrate:** planner builds MigrationPlan from DetectedState ([2780cea](https://github.com/lazynet/lazy-harness/commit/2780ceaab5d87842804fb95414fc00d220077d66))
* **migrate:** remove deployed scripts step ([8cf4cc8](https://github.com/lazynet/lazy-harness/commit/8cf4cc808a6d5c6970fe737cfbc27908a272c28a))
* **migrate:** top-level detect_state orchestrator ([086fa4d](https://github.com/lazynet/lazy-harness/commit/086fa4dd3c593c23e08392a05d3e99cf14862169))
* profile management (list, add, remove, resolve) ([4f97ebe](https://github.com/lazynet/lazy-harness/commit/4f97ebec16b5f06227509e5bcce018f2ae73c945))
* **profile:** lh profile move — relocate project history between profiles ([0d33b29](https://github.com/lazynet/lazy-harness/commit/0d33b292d131dc07371e3db65310a81562491c6a))
* **run:** lh run launcher + lh profile envrc + agent binary resolution ([bf1cb1d](https://github.com/lazynet/lazy-harness/commit/bf1cb1dab6786ad17ec68bce30bc9f1b99a29bd7))
* **selftest:** cli integrity check ([c95919c](https://github.com/lazynet/lazy-harness/commit/c95919c06970e5a173ccda7acf2a1a5bd87708a4))
* **selftest:** config integrity check ([4bae343](https://github.com/lazynet/lazy-harness/commit/4bae3436238f90885652931d17219afcf7ba232e))
* **selftest:** hooks check ([b4056aa](https://github.com/lazynet/lazy-harness/commit/b4056aaf0c8c73872ee9062eb81240fd3f3158f3))
* **selftest:** knowledge check ([1545c59](https://github.com/lazynet/lazy-harness/commit/1545c590747a177c207f1d993aa9175c6e6d6b39))
* **selftest:** monitoring check ([39827b5](https://github.com/lazynet/lazy-harness/commit/39827b5b3fd80e00c5161f7994d182e04d689467))
* **selftest:** profile health check ([a12f6dc](https://github.com/lazynet/lazy-harness/commit/a12f6dc3fe2db007d98c657e1d9c1cc5185cdc09))
* **selftest:** result types and runner skeleton ([b692c52](https://github.com/lazynet/lazy-harness/commit/b692c522089a60491283ed2f2978e48e10ee7dd6))
* **selftest:** scheduler check ([aaa6d15](https://github.com/lazynet/lazy-harness/commit/aaa6d15e17dae89b3646aa6e7c12fd26ee88e2be))
* **statusline:** port claude-statusline.sh to lh statusline ([5702dad](https://github.com/lazynet/lazy-harness/commit/5702dadbea9994ea2f040644a676ee87117c7f15))
* **status:** port 9 lcc-status views to lh status ([3d1ee31](https://github.com/lazynet/lazy-harness/commit/3d1ee31b034ff68d562f7f788c96746008f09822))
* TOML config loading, validation, and persistence ([c739a30](https://github.com/lazynet/lazy-harness/commit/c739a30dbdd36190d3aa13a86b2505c097728f76))


### Bug Fixes

* dedup ingest by message id, align pricing with ccusage ([#2](https://github.com/lazynet/lazy-harness/issues/2)) ([c35b293](https://github.com/lazynet/lazy-harness/commit/c35b2930bf6c7e09a7a315102d73a4dc60bbf16b))
* lint and format cleanup ([d605cb7](https://github.com/lazynet/lazy-harness/commit/d605cb7c932dbdbe353d9a30bf6c7274ef886a88))
* lint and format cleanup for phase 2 ([b81f0a6](https://github.com/lazynet/lazy-harness/commit/b81f0a642bddc867e7516e5dbe1b0fe61785217b))
* lint and format cleanup for phase 3 ([99dc91e](https://github.com/lazynet/lazy-harness/commit/99dc91e420f24c798a357ff1297bafa63871c8fa))
* **migrate,init:** emit correct [profiles.&lt;name&gt;] TOML format ([bff3566](https://github.com/lazynet/lazy-harness/commit/bff35662caa29fdea19efd849f1b0232b8a8811a))
* **migrate:** detect both com.lazy.* and com.lazynet.* launch agents ([ae5c7dd](https://github.com/lazynet/lazy-harness/commit/ae5c7dd5a33290f11a98b44ab32e0a78b38de1d4))
* **migrate:** include knowledge_paths in has_existing_setup ([7592669](https://github.com/lazynet/lazy-harness/commit/7592669d7ba22e4102e820e809e2ab8005d5e304))


### Documentation

* add backlog tracking file ([7853db5](https://github.com/lazynet/lazy-harness/commit/7853db5ae7cb9f68ff66092d0ca00b211880b7fa))
* add How section, expand architecture ADRs, drop history from nav ([57d411c](https://github.com/lazynet/lazy-harness/commit/57d411c12c95aff783fae5b507ef23f25672abf3))
* adopt strict TDD in CLAUDE.md ([f97ac57](https://github.com/lazynet/lazy-harness/commit/f97ac57b69789f1d6bd3d5c82eeb4572d9b704eb))
* init CLAUDE.md, rewrite README, scrub personal refs from public pages ([efd6806](https://github.com/lazynet/lazy-harness/commit/efd68068889847a644d514ac1c698ab938fc9a0c))
* initial ADRs (001-004, 007) ([12fba73](https://github.com/lazynet/lazy-harness/commit/12fba73193573296220745f16be00903df0a819d))
* migrate 13 legacy ADRs from lazy-claudecode ([85c904b](https://github.com/lazynet/lazy-harness/commit/85c904b1a6837da82815f444467c9fbb11be3b84))
* migrate history (genesis, lessons-learned, specs, plans, workflows) ([15b0991](https://github.com/lazynet/lazy-harness/commit/15b09916635f7e6fd0a32b776a62d750c2835061))
* mkdocs material scaffolding ([51dc0ae](https://github.com/lazynet/lazy-harness/commit/51dc0ae33672b5036632dec4459816b066dfd8f7))
* phase 4 content pages (why, getting-started, reference, architecture) ([4b6fb65](https://github.com/lazynet/lazy-harness/commit/4b6fb65bf0c8b85475ec81dec38d2eb890e52939))

# YC Lian PR Review DNA — Grounded Exemplars

Distilled from 82 GitHub PR comments (22 PRs) and 6 Bitbucket PR comments (2023–2026). Use these exemplars to calibrate tone (telegraphic, direct, zero fluff) and review focus.

## 1. Never Silence Errors / Fail Loudly
- `servicerocket-ops/sros#54` (`index.js:54`): *"If I'm reading it right, we are always silencing errors, and returning 200."*
- `servicerocket-ops/sros#54` (`index.js:169`): *"I believe this is a bug. You should be throwing error instead, not return."*
- `servicerocket-ops/scripts#7` (`mc006-create-aws-sso-user.yml:48`): *"generally will agree that we can have uncaught errors to fail the entire execution without try block."*

## 2. Test Public Interfaces & Real Past Bugs (Not Coverage % Theater)
- `servicerocket-ops/sros-netsuite#328`: *"test coverage % is nice to have, but doesn't necessarily address quality issues. Start with present and past issues brought up by Alfie..."*
- `servicerocket-ops/sros-netsuite#328`: *"the next one we should make on public methods/interfaces."*

## 3. Runtime Config Hygiene & No Env Cross-Contamination
- `servicerocket-ops/sros#28` (`box_helper.py:8`): *"`DEBUG`? Should we pick this up from a config or at runtime instead?"*
- `servicerocket-ops/sros#19`: *"No. It isn't running at your end because you have `.tfvars` file(s), get rid of them. I have explained to you on Friday that you were abusing variable usage."*
- `servicerocket-ops/sros-mytaskbroker#2` (`config.js:23`): *"To avoid cross contamination, can/should I introduce `config.prod.js`, and `config.dev.js`?"*

## 4. Canonical Repo Structure & Sibling Patterns by Exact Reference
- `servicerocket-ops/sros-coe-integrations#2` (`coe-seed.json:1`): *"Let's call this file `loom-space-member-seed.json`, and have a `loom-space-members.js` companion. Refer to `gchat-scribe/src/config` for the 'pattern'."*
- `servicerocket-ops/sros-netsuite#328`: *"source code should all be moved under `src`, example: ..."*
- `servicerocket-ops/sros#54` (`index.js:66`): *"Use `_` prefix for non 'public' function."*
- `servicerocket-ops/sros#19` (`.gitignore:20`): *"Remove this. Why are we excluding `srp/` module? This will cause bugs in the future or waste someone's time..."*

## 5. README by Default & Link-Not-Duplicate Playbooks
- `servicerocket-ops/sros-netsuite#341`: *"As always, our default action is to add a README, even when you aren't asked. The purpose is to help API users to know the endpoints, params, responses, and errors."*
- `servicerocket-ops/sros#28` (`DEPLOY.md:30`): *"Probably can skip this line - and go with having a playbook that talks about GCloud set-up and deployment. This section could just be left with the link to that playbook."*

## 6. Hard Binary Security Calls + Deployment & Dead-Code Parity
- `servicerocket-ops/sros-coe-integrations#2` (`package.json:15`): *"This is not safe."*
- `servicerocket-ops/sros-workflows#15`: *"I will merge this after: > The code from `sros-coe-integrations` `getRecordsFromGuardDog` doesn't seem to have been deployed to `it-p2p:hs2ons-get-records`."*

## 7. Idempotency & Ticket Attribution
- `servicerocket-ops/sros-mytaskbroker#4` (`index.test.js:122`): *"Got it. Using `hsTaskId` as a way to prevent duplicate."*
- `servicerocket-ops/sros-mytaskbroker#2`: *"just want to note that the PMO issue attributed isn't correct. We should use PMO-1054."*

## 8. Velocity & Crediting Good Craft
- `servicerocket-ops/sros-netsuite#296`: *"I'm going ahead to merge as the code isn't dangerous."*
- `servicerocket-ops/sros#19`: *"Are you merging this? Delaying the merge will cause drift and conflicts for you to fix later."*
- `servicerocket-ops/sros#29` (`main.py:214`): *"I actually didn't know, or have forgotten about, the use of inner function in Python. Nice."*

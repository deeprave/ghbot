# Design: Update README

## Overview

Reshape the opening of `README.md` around the maintenance questions ghbot answers. Retain the
existing command, configuration, authentication, schema, and availability reference as the
authoritative detailed material.

## Structure and content

1. Introduce ghbot as a read-only reporting tool for selected repositories or owners. Briefly
   identify security, open work, release drift, settings, and activity as example questions.
2. Give concise runnable examples tied to those questions, including standalone reports and
   `combo`. Check option placement and available formats against the current CLI.
3. Describe a human workflow from scan to investigation and follow-up, and an agent-assisted
   workflow using structured JSON as input to human-reviewed prioritisation or preparation.
4. Explain that ghbot does not modify repositories, create issues, merge pull requests or change
   security settings. Call out unavailable data and exit status 8 as requiring follow-up.
5. Link or lead naturally into the existing detailed reference; avoid duplicating its contracts.

Examples use existing report names and current options; they do not depend on the queued
multi-report or date-parsing changes. This work changes documentation rather than a product
capability, so the existing release-inventory capability remains unchanged.

## Verification

Check each example and stated report limitation against CLI help and current code/reference.
Review the Markdown structure, links, Australian English, and the treatment of partial or
unavailable results. Run the project's documented verification gates; avoid tests that only assert
README wording.

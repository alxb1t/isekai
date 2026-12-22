## ADDED Requirements

### Requirement: Render is disabled for a queue naming a Civitai file when the surface holds no Civitai key

The system SHALL disable Render, naming the file and the key, when a collection's queued renders include one whose choice
names a Civitai file and the surface's environment holds no key for Civitai, and SHALL count the time to land such files
in the boot seconds the dialog quotes, so that its parts add up to its estimate.

The session refuses the same queue before it rents, and the app refuses first because its Render opens the window's
volume before its child asks ([D36](../../../docs/decisions.md#d36--a-render-session-is-isekai-render)). The key is read
from `.env` at each quote, so adding it needs no restart.

#### Scenario: without a Civitai key Render is disabled for such a queue
- **Key:** `ui:render-civitai:without-a-key-render-is-disabled`
- **Layers:** unit
- **WHEN** the quote holds a render whose choice names a Civitai file and the environment holds no Civitai key
- **THEN** Render is disabled, naming the file and the key

#### Scenario: the quote's boot holds the landing
- **Key:** `ui:render-civitai:the-quote-boot-holds-the-landing`
- **Layers:** unit
- **WHEN** the quote holds a render whose choice names a Civitai file, and the environment holds the key
- **THEN** the quoted boot seconds are the configured boot plus the configured time to land the files
- **AND** the estimate is the sum of the boot, the images and the teardown

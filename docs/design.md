# Design

## UI/UX Principles

The interface is a working research desk, not a landing page. The left side is conversation and controls; the right side is the generated artifact. The evaluator should always know what model is running, whether the corpus is indexed, and where the answer came from.

## Information Architecture

- Header: product name and new-chat control.
- Status strip: provider, model, indexed chunk count.
- Chat stream: user/assistant messages and collapsible citations.
- Composer: mode controls and message input.
- Artifact viewer: persistent side panel for Markdown or HTML output.

## Key States

- Empty: suggests the three core jobs without explaining implementation details.
- Loading: send button is disabled while the request is in flight.
- Error: API failures appear near the conversation.
- Cited answer: citations are collapsible to keep the answer skimmable.
- Artifact: rendered beside chat so users can iterate without context switching.

## Responsive Behavior

Desktop uses a two-column workspace. Smaller screens stack chat first and artifact second so the core conversational task remains accessible.

## Accessibility

- Buttons use semantic elements and titles for icon controls.
- Colors preserve readable contrast on the primary surfaces.
- Keyboard submission uses Ctrl/Cmd+Enter while regular Enter remains available for line breaks.
- Content is rendered as semantic Markdown where possible.

## Design Decisions

The visual style borrows from a transcript desk: warm paper, ink-green controls, subtle grid lines, compact status chips, and plain typography. The one memorable gesture is the always-on artifact bench beside the chat, reflecting the assignment's emphasis on reusable work product rather than chat alone.

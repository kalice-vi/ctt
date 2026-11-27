# Third-party notices

CTT's task workflow wording and first-turn skill-discovery pattern were adapted in part from Superpowers. Renaming or editing wording does not remove licensing obligations. The permission notice is retained below for any substantial adapted portions.

Source: https://github.com/obra/superpowers
Installed source inspected: Superpowers 7.0.1, LICENSE and bootstrap/skills.

MIT License

Copyright (c) 2025 Jesse Vincent

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Other design sources

The repository patterns listed below informed the original stdlib controller
design; their code is not redistributed wholesale. If code is subsequently
vendored, preserve the applicable license, copyright and NOTICE.

- Semantic Router (MIT): chain/fall-through and calibrated decision interface.
- pyjev (Apache-2.0): named/versioned decision contracts and fingerprints.
- Graphiti (Apache-2.0): retrieval fusion/diversity and answer-shape validation.
- AnswerDotAI/rerankers (Apache-2.0): per-candidate relevance batching.
- OpenEvals (MIT): retrieval relevance and groundedness criteria.
- LangGraph (MIT): thread/version/checkpoint/pending-write concepts.

## Council pattern

The four-voice ambiguity pattern (Architect / Skeptic / Pragmatist / Critic)
distilled into CTT's decision guidance was informed by the Council skill, whose
installed metadata records `origin: ECC`. Only the general pattern was used; no
Council source code or text was copied into this repository. The installed
skill carried no separate license file; if any Council text is later vendored,
obtain and retain its applicable license and copyright notice before shipping.

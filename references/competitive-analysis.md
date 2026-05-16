# Confluence KM Competitive Analysis

**Date:** 2026-05-16  
**Analysis Scope:** GitHub Confluence AI Agent tools

---

## Projects Analyzed

| Project | Stars | Language | Created | MCP | Notes |
|---------|-------|----------|---------|-----|-------|
| putcho01/atlassian-cli | 1 | Go | 2026-04-10 | ✅ | Jira+Confluence, Cloud+DC |
| Shadowgandor/confluence-tools | 0 | TypeScript | 2026-05-10 | ✅ | Cloud only |
| kubot64/conflux | 0 | Go | 2026-03-05 | ❌ | DC only, AGENTS.md |
| mantrandev/confluence-cli | 0 | Shell | 2026-05-11 | ❌ | zsh + acli wrapper |
| **confluence-km (ours)** | N/A | Shell+Python3 | 2026-04-28 | ❌ | DC only, zero-install |

---

## Feature Comparison

### Core Capabilities

| Feature | confluence-km | atlassian-cli | confluence-tools | conflux |
|---------|---------------|---------------|------------------|---------|
| Confluence CRUD | ✅ | ✅ | ✅ | ✅ |
| Blogpost support | ✅ | ❌ | ❌ | ❌ |
| Jira support | ❌ | ✅ | ✅ | ❌ |
| Cloud auth | ❌ | ✅ | ✅ | ❌ |
| DC auth (PAT) | ✅ | ✅ | ❌ | ✅ |
| Markdown conversion | ❌ | ✅ | ✅ | ✅ |
| Attachment mgmt | ❌ | ✅ | ❌ | ✅ |
| Label mgmt | ❌ | ✅ | ❌ | ❌ |
| Page tree | ⚠️ (ancestors) | ✅ | ❌ | ✅ |
| MCP server | ❌ | ✅ | ✅ | ❌ |
| Zero-install | ✅ | ❌ | ❌ | ❌ |

---

## Our Unique Advantages

1. **Zero-dependency** — Pure curl + python3, no compile/install step
2. **Blogpost support** — Only project supporting blogpost type
3. **Transparent REST API** — No abstraction layer, directly auditable
4. **Vivo KM optimized** — Designed for Confluence Data Center (km.vivo.xyz)
5. **Comprehensive XHTML docs** — Detailed format guide with pitfalls

---

## Their Advantages

1. **MCP servers** — Standardized AI agent integration (atlassian-cli, confluence-tools)
2. **Markdown conversion** — Auto convert .md → Confluence storage format
3. **Jira integration** — Unified Atlassian tooling (atlassian-cli)
4. **Attachment support** — Upload/download files (atlassian-cli, conflux)
5. **Type safety** — Go/TypeScript with compile-time checks

---

## Recommended Improvements (Priority Order)

| Priority | Feature | Effort | Rationale |
|----------|---------|--------|-----------|
| P0 | Add MCP server | 4h | Emerging AI agent standard |
| P1 | Markdown → XHTML | 2h | Lower usage barrier |
| P1 | Attachment upload | 2h | Common requirement |
| P2 | Label management | 1h | Feature completeness |
| P2 | Page tree query | 2h | Better navigation |

---

## Strategic Positioning

**confluence-km is optimal for:**
- Internal vivo KM (Confluence DC)
- Rapid deployment (no install)
- Transparent, auditable operations
- AI agent use with direct REST API templates

**Consider other tools when:**
- Need Jira + Confluence unified
- Require MCP server integration
- Need Cloud (atlassian.net) support
- Require attachment/label management

---

## Key Takeaways

1. **REST API approach is valid** — No project does something fundamentally better for DC-only use
2. **MCP is the main gap** — atlassian-cli and confluence-tools have MCP servers
3. **Blogpost support is unique** — We're the only project supporting blogpost type
4. **Zero-install is rare** — Most projects require go install or npm install
5. **All projects are new** — All analyzed projects created in 2026, field is emerging

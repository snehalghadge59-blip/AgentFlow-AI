# Agent Workflow & Multi-Agent Interaction Patterns

## 1. Specialist Agent Taxonomy

| Agent Name | Module | Primary Responsibilities |
|---|---|---|
| **Supervisor Agent** | `src/agents/supervisor.py` | Query decomposition, risk assessment, intent classification, dynamic path construction. |
| **Research Agent** | `src/agents/research_agent.py` | Technical investigations, specifications gathering, external data extraction. |
| **Analysis Agent** | `src/agents/analysis_agent.py` | Comparative trade-off evaluation, feature matrices, quantitative metric scoring. |
| **RAG Agent** | `src/agents/rag_agent.py` | Semantic vector search across uploaded documents (PDF, DOCX, TXT), source grounding. |
| **Fact-Check Agent** | `src/agents/fact_check_agent.py` | Claim verification, hallucination detection, overall confidence scoring. |
| **Reviewer Agent** | `src/agents/reviewer_agent.py` | Completeness quality gate, checking alignment with original user prompt. |
| **Approval Node** | `src/agents/approval.py` | Native LangGraph `interrupt()` pause for human decision on high-risk actions. |
| **Report Agent** | `src/agents/report_agent.py` | Executive report synthesis, markdown table formatting, source citation embedding. |

---

## 2. Dynamic Routing Pathways

```
[ User Request ]
       |
       v
[ Supervisor ]
       |
       +---> Simple Query ---------> [ Research ] -----------------------------------------------> [ Report ] -> [ END ]
       |
       +---> Document Q&A ---------> [ RAG ] -----------> [ Fact Check ] ------------------------> [ Report ] -> [ END ]
       |
       +---> Complex Comparison ---> [ Research ] -> [ Analysis ] -> [ RAG ] -> [ Fact Check ] -> [ Reviewer ] -> [ Report ] -> [ END ]
       |
       +---> High-Risk Decision ---> [ Research ] -> [ Analysis ] -> [ RAG ] -> [ Fact Check ] -> [ Reviewer ] -> [ Approval (PAUSE) ]
                                                                                                                          |
                                                                                                           +--------------+--------------+
                                                                                                           |                             |
                                                                                                           v (Approved)                  v (Rejected)
                                                                                                       [ Report ] -> [ END ]         [ Failed ] -> [ END ]
```

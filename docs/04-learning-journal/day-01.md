# Day 1 — Product Planning and System Design

## 1. Today's Objective

Define the StockFlow AI problem, users, initial scope, system architecture, and conceptual database design before starting implementation.

## 2. Concepts to Learn

- SDLC and Agile development.
- Functional and non-functional requirements.
- Client-server architecture.
- Modular monoliths compared with microservices.
- Database normalization and ER diagrams.

Record personal notes and examples here after reviewing the concepts.

## 3. Technologies Planned

| Technology | Purpose | Reason for selection |
| --- | --- | --- |
| React | Browser-based user interface. | Supports reusable UI components and interactive business workflows. |
| Django REST Framework | Backend API and business rules. | Provides a structured Django-based approach for building and validating REST APIs. |
| PostgreSQL | Relational data storage. | Fits the related business, product, and transaction records and supports database transactions. |

## 4. Planning Work

Created the initial problem statement, functional and non-functional requirements, architecture overview, database design, and project README. No application code or runtime feature was implemented as part of this planning work.

## 5. How the Planned System Works

1. A user works in the React application.
2. React sends a request to the Django REST Framework API.
3. The backend authenticates the user and checks role and business access.
4. The backend validates input and applies business rules.
5. Django ORM operations read or write PostgreSQL data.
6. The API returns a response for the frontend to display.

## 6. Important Design Decisions

- Start with a modular monolith rather than independently deployed microservices.
- Plan a business boundary in the data model so records can be isolated by business.
- Treat backend authorization and inventory validation as authoritative.
- Make purchases and sales atomic, and record stock movements for traceability.
- Keep future AI features advisory and read-only with respect to inventory.

## 7. Human vs AI Contribution

This journal records a planning draft prepared with AI assistance. The project owner should review the requirements and decisions, change anything that does not match their goals, and record their own contributions and understanding here.

## 8. Problems and Solutions

| Problem | Root cause | Solution |
| --- | --- | --- |
| The roadmap's Day 1 deliverables section appears to say “None” before listing planning documents. | Likely document formatting or extraction inconsistency. | Follow the listed documents and the final recommendation to complete and review the planning documents before Day 2. |

## 9. Testing and Review

- **Tests performed:** No software tests; no application code was written.
- **Planning review:** Confirm requirements, architecture, and data model agree before beginning implementation.
- **Status:** Planning draft; requires project-owner review.

## 10. Technical Decisions

The proposed stack is React, Django REST Framework, and PostgreSQL. The backend is planned as a modular monolith. The initial data model assumes separate business data boundaries; confirm whether users may belong to multiple businesses before implementing membership and permissions.

## 11. Interview Preparation

**Q1. Why start with a modular monolith?**  
It keeps deployment and development simpler for an MVP while allowing code to be organized around business responsibilities.

**Q2. Why should inventory rules be enforced by the backend?**  
Clients can be modified or bypassed. The backend must enforce validation and permissions consistently for every API request.

**Q3. Why use a database transaction for a sale?**  
A sale affects multiple related records. A transaction ensures they are all committed together or rolled back together if the operation fails.

## 12. What I Can Explain Independently

Complete this section after reviewing the architecture and database design in your own words.

## 13. Revision Required

Record any concepts, requirements, or design choices that still need clarification.

## 14. GitHub Commit

Record the commit message after the planning documents have been reviewed and committed.

## 15. Tomorrow's Objective

Set up the Python environment, Django project, PostgreSQL connection, and initial Django app structure, after confirming the Day 1 planning decisions.

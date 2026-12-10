# Problem Statement

## Project summary

StockFlow AI is an inventory and business operations platform for small businesses. It aims to give authorized users one place to manage products, record purchases and sales, monitor stock, and review basic business activity.

## Problem

Small businesses may track products, purchases, and sales in separate spreadsheets or manual records. This makes it difficult to keep stock counts current, identify low-stock products, and trace why inventory changed. Inaccurate or disconnected records can lead to avoidable stock shortages, overselling, and unreliable business summaries.

## Target users

- **Business owner or operations manager (Admin):** Oversees the business's inventory workflows, manages team access, and reviews business reports.
- **Inventory, purchasing, or sales staff (Staff):** Handles day-to-day product and contact updates, purchases, and sales.

Customers and suppliers are business records managed by users; they are not user roles in the MVP. A user's role is assigned for each business they belong to, so the same person may have different access in different businesses. The functional requirements define the MVP permissions for each role.

## Proposed solution

Build a web application with a React frontend, a Django REST Framework API, and a PostgreSQL database. The application will connect product records with purchase, sale, and stock movement history. The backend will enforce access permissions and inventory rules so that users cannot rely on client-side checks alone.

## MVP outcome

An authorized user should be able to manage products and related records, record purchases and sales, and see stock updated consistently. A sale must not reduce stock below zero, and stock changes must be traceable. The MVP will also provide basic inventory and sales summaries.

## Scope and boundaries

The initial project focuses on small-business inventory workflows. It is not intended to replace accounting software, process payments, run an e-commerce storefront, or provide a full enterprise resource planning (ERP) system.

The data model isolates records belonging to different businesses. A user may belong to more than one business and can have a different role in each. The first demonstration may use one business.

Demand forecasting and a read-only AI assistant are later features, not prerequisites for the MVP. Any future AI feature may explain authorized business data and recommendations, but must not directly change inventory.

## Success criteria

- Users can complete the MVP product, purchase, and sales workflows.
- Purchases and sales update stock and transaction history consistently, including when an operation fails.
- A sale cannot oversell available stock.
- Users can access only business records they are authorized to use.
- Automated tests cover the critical inventory and authorization rules.
- The project is documented well enough to demonstrate and explain its behavior accurately.

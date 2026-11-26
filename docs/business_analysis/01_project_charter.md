# Project Charter — Corporate Credit Risk & Early Warning System (CreditWatch EWS)

| Metadata | Value |
|---|---|
| **Document ID** | DOC-BA-001 |
| **Version** | 1.0 |
| **Author** | Sheikh Samsuddin Rahaman |
| **Date** | 2026-11-25 |
| **Status** | Approved (Simulated Portfolio Sign-Off) |
| **Intended Audience** | Credit Risk Committee, CRO, IT Architecture, Risk Analysts, QA |

## 1. Executive Summary
CreditWatch EWS is an independent enterprise transformation case study simulating a mid-to-large Indian commercial bank's transition from manual Excel-based corporate credit monitoring to an automated, auditable Early Warning System (EWS).

## 2. Business Problem & Objectives
Manual quarterly reviews delay distress detection, fragment financial/repayment data, and lack auditability. CreditWatch EWS centralises borrower monitoring, automates 20 EWS rules, delivers explainable Model A risk scoring (0–100) and Model B 12-month PD estimation, and enforces RBAC-governed alert case management.

## 3. Scope & Out-of-Scope
- **In-Scope:** Synthetic corporate portfolio (borrowers, facilities, 12Q financials, 36M repayments), Model A & B, 20 EWS rules, Stress Testing (simplified ECL), FastAPI + Streamlit app, Power BI star schema, BA & UAT pack.
- **Out-of-Scope:** Core banking live integration, automated loan sanction/rejection, certified IFRS 9 / Ind AS 109 accounting engine.

## 4. Governance & Simulated Sign-Off
Sponsored by Simulated Chief Risk Officer (CRO). *Disclaimer: Independent portfolio project; not commissioned by an actual bank.*

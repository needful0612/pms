# Project Management System

### **Overview**
I started this project to bridge the communication gap between management teams and developers. The goal was to build a system that translated high-level project milestones into actionable tasks, specially for developers.

### **Current Status: Halted**
**The "Why":** To make this a viable solution for a company to adopt, the roadmap forward is heavily UI-centric. As I am steering my career toward becoming a Backend/Infrastructure Engineer, grinding out feature-heavy CRUD views isn't the best use of my bandwidth.

For now, the project already got a good foundation—specifically the Permission Resolution Logic and the Auth Service with Token Rotation.


## System Architecture & Schema

The system is designed with a decoupled architecture, splitting logic into three primary applications: Log, Auth, and PMS Core.

### **1. Authentication App**
An identity and session management system using Refresh Token Rotation.
* **Token Logic:** Issues short-lived Access Tokens and DB-backed Refresh Tokens.
* **Session Security:** Tokens are unique to the User + IP + User Agent combination. If a user logs in via a different browser, a new distinct session is initiated.
* **Rotation:** Refreshing an access token automatically rotates the refresh token, immediately discarding the old one to prevent replay attacks.

### **2. Permission Resolution Engine**
This is the core technical accomplishment of the project. It handles a hierarchical permission model (Role -> Group -> Member Overrides).
* **Effective Permissions:** Computes a "permission summary" per project by merging global roles, project-specific groups, and individual member overrides.
* **Optimization:** Logic is designed to be precomputed and cached to avoid expensive relational joins on every request.

### **3. Data Model & Integrity**
The system uses Class Table Inheritance for all core objects.

#### **Entity Framework**
Every project object (Project, Phase, Task, Goal) inherits from a central Entity table.
* **Fields:** UUID, entity_type (Enum), name, owner, is_active, deleted_at.
* **Logic:** Ensures unified ownership and soft-delete capabilities across the entire system.

#### **Relational Hierarchy**
* **Project:** The high-level container with estimate_time and status.
* **Phase:** Linked to a Project. Logic ensures Phase dates stay within Project date boundaries.
* **Task:** Linked to a Phase. Supports Priority, Status, and TaskDependencies to prevent circular waits.

---

## Audit & Logging Layer

**General Logs:** Tracks user_id, ip, action, and status (SUCCESS/FAIL).

## Accomplishments & Verified Logic
* **CRUD Operations:** Basic CRUD and soft-deletion are fully implemented and unit-tested for all core models.
* **Auth Flow:** Handshake from Identity Provider to PmsUser context is verified.
* **Date Integrity:** Service-level validation prevents invalid chronological data entry across the Project/Phase hierarchy.
# TravelIQ — Intelligent Travel Business Automation

An AI-powered business management and automation platform designed for travel agencies and tour operators.

TravelIQ centralizes customer enquiries, booking management, business analytics, AI itinerary generation, quotations and automated follow-ups into a single workspace.

## Key Features

- **Customer CRM:** Manage customer enquiries and sales pipelines.
- **Business Analytics:** Monitor booking value, conversion rates and destination demand.
- **AI Itinerary Generator:** Generate personalized travel itineraries using Google Gemini.
- **Quotation Studio:** Calculate package pricing, markup and estimated profit.
- **PDF Quotations:** Generate professional customer-facing quotations.
- **Travel Package Management:** Save, edit and manage travel packages.
- **Workflow Automation:** Automate enquiry acknowledgements and scheduled follow-up reminders using n8n.
- **Agency Branding:** Customize business identity and quotation preferences.
- **Authentication:** JWT-based authentication and password hashing.
- **CSV Export:** Export customer enquiry records.


## Product Screenshots

### Business Overview Dashboard
![Dashboard](screenshots/dashboard.png)

### Customer Enquiry Management
![Enquiries](screenshots/enquiries.png)

### AI-Powered Itinerary Generator
![AI Itinerary](screenshots/itinerary.png)

### Quotation and Pricing Studio
![Quotation](screenshots/quotation.png)

### Travel Package Management
![Packages](screenshots/packages.png)

### Workflow Automation Centre
![Automation](screenshots/automation.png)

### Secure Login
![Login](screenshots/login.png)


## Technology Stack

| Component | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| Artificial Intelligence | Google Gemini |
| Automation | n8n |
| Authentication | JWT, Argon2 |
| Data Visualization | Recharts |
| PDF Generation | ReportLab |

## System Architecture

```mermaid
flowchart TD
    A[Customer Enquiry Form] --> B[n8n Automation]
    B --> C[FastAPI Backend]
    D[Next.js Dashboard] --> C
    C --> E[Database]
    C --> F[Gemini AI]
    C --> G[PDF Generator]
    B --> H[Email Notifications]
```

## Business Benefits

- Reduce repetitive administrative work.
- Improve customer follow-up consistency.
- Generate personalized travel proposals faster.
- Centralize customer and booking information.
- Support data-driven business decisions.
- Simplify travel package pricing.

## Project Structure

```text
traveliq/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── ai_engine.py
│   ├── quotation.py
│   ├── packages.py
│   ├── agency.py
│   ├── auth.py
│   ├── security.py
│   └── requirements.txt
├── frontend/
├── .gitignore
└── README.md
```

## Development Status

TravelIQ is currently a functional single-agency prototype undergoing deployment preparation.

The frontend has successfully passed production compilation and TypeScript validation.

## Future Roadmap

- Cloud deployment
- Multi-agency SaaS architecture
- Persistent cloud database
- WhatsApp integration
- Customer booking portal
- Payment integration
- Advanced automation analytics
- Subscription management

## Developer

**Mushtaq Ul Haque**

B.Tech — Computer Science and Engineering

GitHub: https://github.com/mushtqqq

---

TravelIQ — Simplifying the business behind every journey.

[![Discord](https://img.shields.io/badge/Discord-%40Invoify-000000?style=flat&logo=Discord&logoColor=#5865F2)](https://discord.gg/uhXKHbVKHZ)
# Invoify

Invoify is a web-based invoice generator application built with Next.js 13, TypeScript, React, and the Shadcn UI library. It provides an easy way to create and manage professional invoices.

![Invoify Website image](/public/assets/img/invoify-web-app.png)

## Table of Contents

- [Invoify](#invoify)
  - [Table of Contents](#table-of-contents)
  - [Technologies](#technologies)
    - [Core Technologies](#core-technologies)
    - [Additional Dependencies](#additional-dependencies)
  - [Roadmap](#roadmap)
  - [Demo](#demo)
  - [Getting Started](#getting-started)
    - [Prerequisites](#prerequisites)
    - [Installation](#installation)
    - [Customizing the dev autofill (optional)](#customizing-the-dev-autofill-optional)
    - [Expense-reimbursement invoices (optional)](#expense-reimbursement-invoices-optional)
  - [License](#license)


## Technologies

### Core Technologies

- **Next.js:** React framework for SSR and client-side navigation.
- **TypeScript:** JavaScript superset with static typing.
- **Shadcn-UI:** UI library for enhanced visuals.
- **Tailwind:** Utility-first CSS framework.
- **React Hook Form:** Form management for React.
- **Zod:** TypeScript-first schema validation.
- **Puppeteer:** PDF generation with headless browsers.

### Additional Dependencies

- **Nodemailer:** Node.js module for sending emails.
- **Lucide Icons:** Collection of customizable SVG icons.

## Roadmap

- [x] **Easily Create Invoices:** Utilize a simple form to quickly generate invoices.
- [x] **Save for Future Access:** Store your invoices directly in your browser for easy retrieval.
- [x] **Retrieve Invoices Effortlessly:** Load and access invoices seamlessly from your saved list.
- [x] **Flexible Download Options:** Download invoices directly or send them via email in PDF format.
- [x] **Template Variety:** Choose from multiple (currently 2) invoice templates.
- [x] **Live Preview:** Edit the form and see changes in real-time with the live preview feature.
- [x] **Export in Various Formats:** Export invoices in different formats, including JSON, XLSX, CSV, and XML.
- [ ] **I18N Support:** i18n support with multiple languages for UI and templates.
- [ ] **Themeable Templates:** Select a theme color for the invoice
- [ ] **Custom Inputs:** Define your own inputs that are missing from the default invoice builder. (Ex: VAT number)
- [ ] **Individual Tax for Line Items:** Add tax details for a specific line item other than the general tax

## Demo

> [!NOTE]
> Please be advised that there are currently issues when using this application in the Mozilla Firefox browser. For more information, refer to [Issue #11](https://github.com/aliabb01/invoify/issues/11).

Visit the [live demo](https://invoify.vercel.app) to see Invoify in action.

## Getting Started

Follow these instructions to get Invoify up and running on your local machine.

### Prerequisites

- Node.js and npm installed on your system.

### Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/al1abb/invoify.git
   cd invoify
   ```
2. Install dependencies
   
   ```bash
   npm install
   ```
3. Create an .env.local file with this content (This step is for sending pdf to email feature):
   ```env
   NODEMAILER_EMAIL=your_email@example.com
   NODEMAILER_PW=your_email_password
   ```
4. Start development server

    ```bash
    npm run dev
    ```
5. Open your web browser and access the application at [http://localhost:3000](http://localhost:3000)

### Customizing the dev autofill (optional)

In development, the navbar shows a **DEV** panel with a **"Fill in the form"** button that populates the invoice form with sample data. The default sample lives in the committed `fill-values.local.example.json`.

To make the button fill in *your own* recurring invoice details (sender, client, line items, payment info, etc.), copy the example and edit it:

```bash
cp fill-values.local.example.json fill-values.local.json
```

`fill-values.local.json` is gitignored, so your personal data never gets committed. If the file is absent, the example is used automatically — no setup is required. The invoice/due dates are set to the current date at runtime, so leave them out of the JSON. Restart the dev server after creating the file (`next.config.js` reads it at startup).
### Expense-reimbursement invoices (optional)

`.claude/skills/expense-reimbursement-invoice/` holds a [Claude Code](https://claude.com/claude-code) skill that turns a folder of receipts into a single PDF: an invoice whose every line cites the page its receipt sits on, followed by the receipts in that same order. It posts an `InvoiceType` body straight to this app's `POST /api/invoice/generate` route, so the dev server has to be running, but no browser UI is involved.

It shells out to `poppler` and `qpdf`:

```bash
brew install poppler qpdf
```

Copy the committed example and fill in your own details:

```bash
cp .claude/skills/expense-reimbursement-invoice/reference/config.example.json \
   .claude/skills/expense-reimbursement-invoice/config.local.json
```

`config.local.json` is gitignored, exactly like `fill-values.local.json`, so your sender, client and bank details never get committed. Invoke the skill with `/expense-reimbursement-invoice`.

<!-- LICENSE -->
## License

Distributed under the MIT License. See `LICENSE.txt` for more information.

## Discord
Join the Discord server [here](https://discord.gg/uhXKHbVKHZ)

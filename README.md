# Odoo Energy Device Database (EDDB)

Open-source Odoo 20 modules for a **vendor-neutral energy device database**: a
structured catalogue of inverters, batteries, EV chargers, meters and other
energy devices, plus a public website frontend with a quote-request cart.

The database is the Odoo-side foundation of the **NEXUS** energy integration
stack. It keeps device metadata, manufacturers, suppliers, agents, device types,
capabilities and compatibility in one place, and exposes the catalogue to the
public through a website.

> The Matter/DSL bridge (`nexus_energy_device_nexus_bridge`) is a separate,
> private companion module and is **not** part of this repository.

## Modules

| Module | Version | Purpose |
| --- | --- | --- |
| [`nexus_energy_device_db`](nexus_energy_device_db/) | 20.0.1 | Backend: devices, partners, device types, categories, capabilities, compatibility |
| [`website_energy_device_db`](website_energy_device_db/) | 20.0.2 | Frontend: public catalogue, device pages, quote-request cart, portal |

## Architecture

```mermaid
flowchart TD
    subgraph Backend["nexus_energy_device_db"]
        P["res.partner.eddb (manufacturer / provider / supplier / agent)"]
        D["product.template.eddb (device)"]
        T["product.template.eddb.device_type"]
        C["product.template.eddb.device_category"]
        K["product.template.eddb.device_capability"]
        X["product.compatibility"]
    end

    subgraph Frontend["website_energy_device_db"]
        CAT["/eddb catalogue"]
        DET["/eddb/device/:id"]
        CART["/eddb/quote cart"]
        PORTAL["/my/eddb_quotes and /my/eddb_incoming"]
        QR["eddb.quote.request + line + recipient"]
    end

    P --> D
    T --> D
    C --> T
    K --> D
    X --> D
    D --> CAT
    D --> DET
    D --> CART
    CART --> QR
    QR --> PORTAL
```

Every device is backed by a real `product.template` / `product.product` through
delegation inheritance (`_inherits`), so standard Odoo product features
(variants, pricing, documents, e-commerce) keep working unchanged.

## Features

### Backend (`nexus_energy_device_db`)

- **Energy devices** — manufacturer, suppliers, agents, device type, power
  range, capabilities, compatible products, variants, documents and chatter.
- **Partners** — manufacturers, providers, suppliers and agents, with their
  device lists.
- **Device taxonomy** — categories, types and capabilities.
- **Compatibility** — symmetric product-to-product compatibility links.
- **Kanban, list, search and form views** with power-band filters and grouping.

### Frontend (`website_energy_device_db`)

- **Public catalogue** at `/eddb`, filterable by device type and manufacturer.
- **Device detail pages** at `/eddb/device/<id>`.
- **Quote-request cart** at `/eddb/quote` — add, update and submit devices.
- **Automatic dispatch** of a submitted request to the manufacturers, suppliers
  and agents linked to the requested devices.
- **Customer portal** at `/my/eddb_quotes` and **incoming requests** for
  agents/suppliers at `/my/eddb_incoming`.
- **Backend management** of quote requests and their recipients.

## Requirements

- Odoo **20.0**
- Python 3.12 (the version shipped with Odoo 20)
- PostgreSQL

Module dependencies are declared in each `__manifest__.py`:

- `nexus_energy_device_db` → `base`, `contacts`, `sale_management`, `mail`
- `website_energy_device_db` → `website_sale`, `nexus_energy_device_db`, `mail`

## Installation

1. Clone the repository somewhere on your Odoo addons path:

   ```bash
   git clone https://github.com/xintel-labs/odoo_eddb.git
   ```

2. Add the repository root to `addons_path` in your Odoo configuration.

3. Install the modules, backend first:

   ```bash
   odoo-bin -c odoo.conf -d <database> \
       -i nexus_energy_device_db,website_energy_device_db
   ```

   Or install **Energy Device Database (EDDB)** and then **Energy Device Database
   Frontend** from *Apps*.

## Configuration

1. **Device taxonomy** — under *Energy Device DB → Settings*, create the
   **Energy Device Category**, **Energy Device Type** and **Energy Device
   Capability** records you need.
2. **Partners** — under *Energy Device DB → Energy Device Partner*, create the
   manufacturers, providers, suppliers and agents. A partner's type controls
   where it can be selected.
3. **Devices** — under *Energy Device DB*, create the devices and link the
   manufacturer, suppliers, agents, device type, power range and capabilities.
4. **Publish to the website** — enable **Show Device Type in Website** on the
   device types that should appear in the public catalogue. Devices of hidden
   types are excluded from `/eddb`.
5. **Website menu** — the *Energy Devices* menu entry is added to the main
   website menu automatically.

## Usage

### Backend

```text
Energy Device DB
├── Energy Device Partner
└── Settings
    ├── Energy Device Category
    ├── Energy Device Type
    ├── Energy Device Capability
    └── Product Compatibility

Quote Requests
├── All Requests
└── Incoming Requests
```

### Frontend routes

| Route | Auth | Description |
| --- | --- | --- |
| `/eddb` | public | Device catalogue (filters: `device_type`, `manufacturer`) |
| `/eddb/device/<id>` | public | Device detail page |
| `/eddb/quote` | public | Quote-request cart |
| `/eddb/quote/add` | public (POST) | Add a device to the cart |
| `/eddb/quote/update` | public (POST) | Change a line quantity (`0` removes it) |
| `/eddb/quote/submit` | public (POST) | Submit the request and dispatch it |
| `/eddb/quote/thank-you` | public | Confirmation page |
| `/my/eddb_quotes` | user | Customer's submitted requests |
| `/my/eddb_incoming` | user | Requests addressed to an agent/supplier |

The cart is stored in the website session as a draft `eddb.quote.request`, so it
works for anonymous visitors and is rebound to the customer's partner on login.

## Data model

### `nexus_energy_device_db`

| Model | Description |
| --- | --- |
| `res.partner.eddb` | Energy partner (manufacturer / provider / supplier / agent), delegating `res.partner` |
| `product.template.eddb` | Energy device, delegating `product.template` |
| `product.template.eddb.device_type` | Device type (with website visibility) |
| `product.template.eddb.device_category` | Device category |
| `product.template.eddb.device_capability` | Device capability |
| `product.compatibility` | Symmetric device-to-device compatibility |
| `product.template.eddb.change.device.type` | Wizard to change a device's type |

### `website_energy_device_db`

| Model | Description |
| --- | --- |
| `eddb.quote.request` | Quote-request header (the frontend cart) |
| `eddb.quote.request.line` | A requested device and quantity |
| `eddb.quote.request.recipient` | Dispatch of a request to an agent/supplier |
| `website` (inherit) | Session cart creation, lookup and reset |
| `portal.entry` (inherit) | Portal cards for customers and agents/suppliers |
| `ir.http` (inherit) | Exposes the cart as `request.eddb_cart` |

## Security

| Group | Access |
| --- | --- |
| **EDDB Admins** | Full CRUD on all EDDB and quote-request models |
| **EDDB Moderators** | Create/read/update devices and requests; read taxonomy |
| **EDDB Suppliers/Agents** | Create/read devices and partners; read/update requests addressed to them |
| **Portal** | Read devices; create/read their own quote requests |

Record rules scope quote requests to the requester, to addressed
agents/suppliers, and to the user's companies.

## Development

- Odoo 20 conventions are used throughout: `<list>` (not `<tree>`), no
  `attrs`/`states`, `models.Constraint` for SQL constraints, and `<chatter/>`
  for the chatter.
- The modules are plain Odoo addons; no build step is required.
- Keep the backend (`nexus_energy_device_db`) free of website concerns and the
  frontend (`website_energy_device_db`) free of Matter/DSL concerns.

## Contributing

Issues and pull requests are welcome at
[github.com/xintel-labs/odoo_eddb](https://github.com/xintel-labs/odoo_eddb).

Please keep changes focused, follow the existing Odoo 20 conventions, and
describe the behaviour you changed in the pull request.

## License

This repository is released under the **GNU Affero General Public License v3.0**
(AGPL-3.0). See [LICENSE](LICENSE) for the full text.

Copyright © XINTEL.

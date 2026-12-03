# Energy Device Database (EDDB)

Odoo 20 module that deploys the NEXUS Energy Device Database: the models and
views for managing energy devices, their manufacturers, suppliers and agents.

- **Technical name:** `nexus_energy_device_db`
- **Version:** 20.0.1
- **Category:** Custom
- **License:** AGPL-3
- **Depends:** `base`, `contacts`, `sale_management`, `mail`

## Structure

```text
nexus_energy_device_db/
├── __init__.py
├── __manifest__.py
├── data/
│   └── groups.xml                 # EDDB security groups
├── models/
│   ├── __init__.py
│   ├── res_partner_eddb.py        # res.partner.eddb
│   ├── product_template_eddb.py   # product.template.eddb (+ device type)
│   └── product_compatibility.py   # product.compatibility
├── security/
│   └── ir.access.csv              # Access rights (ir.access)
└── views/
    ├── product_view.xml           # Device + device type views/actions
    ├── partner_view.xml           # Partner views/action
    ├── compatibility_view.xml     # Product compatibility views/action
    └── menu_view.xml              # Menu structure
```

## Models

### `res.partner.eddb` — Energy Device Partner

Delegation inheritance from `res.partner` (`_inherits`) plus the mail mixins
(`mail.thread`, `mail.activity.mixin`) for the chatter.

| Field | Type | Notes |
| --- | --- | --- |
| `partner_id` | Many2one → `res.partner` | Required link (delegation) |
| `eddb_partner_type` | Selection | `manufacturer` / `supplier` / `agent` (required) |
| `eddb_device_ids` | One2many → `product.template.eddb` | Devices manufactured by this partner |
| `eddb_supplier_partner_ids` | Many2many → `res.partner.eddb` | Suppliers (domain: type = supplier) |
| `eddb_agent_partner_ids` | Many2many → `res.partner.eddb` | Agents (domain: type = agent) |

### `product.template.eddb.device_type` — Energy Device Type

| Field | Type | Notes |
| --- | --- | --- |
| `name` | Char | Device type name (required) |
| `description` | Char | Short description |

### `product.template.eddb` — Energy Device Product

Delegation inheritance from `product.template` (`_inherits`) plus the mail
mixins for the chatter. It also exposes the standard product variant UI
(`attribute_line_ids`).

| Field | Type | Notes |
| --- | --- | --- |
| `product_tmpl_id` | Many2one → `product.template` | Required link (delegation) |
| `eddb_partner_manufacturer_id` | Many2one → `res.partner.eddb` | Manufacturer (domain: type = manufacturer) |
| `eddb_partner_supplier_ids` | Many2many → `res.partner.eddb` | Suppliers (domain: type = supplier) |
| `eddb_partner_agent_ids` | Many2many → `res.partner.eddb` | Agents (domain: type = agent) |
| `eddb_device_power_min` | Float | Power from (kW/h) |
| `eddb_device_power_max` | Float | Power to (kW/h) |
| `eddb_device_type_id` | Many2one → `product.template.eddb.device_type` | Device type (required) |
| `compatible_product_ids` | One2many → `product.compatibility` | Compatible products (symmetric) |

### `product.compatibility` — Product Technical Compatibility

Links a main product (e.g. an inverter) to compatible accessories. The relation
is **symmetric**: creating `A → B` automatically creates the reverse `B → A`
(and deleting either side removes both), so both products show the relation.

| Field | Type | Notes |
| --- | --- | --- |
| `source_product_id` | Many2one → `product.template.eddb` | Inverter / main product (required) |
| `compatible_product_id` | Many2one → `product.template.eddb` | Compatible accessory (required; filtered by the compatibility type) |
| `device_type_id` | Many2one → `product.template.eddb.device_type` | Compatibility type (required) |
| `notes` | Text | Technical constraints / notes |

Unique per `(source_product_id, compatible_product_id)`.

## Views

### Devices (`product_view.xml`)

- **List** — name, manufacturer, device type, power from/to.
- **Kanban** — name + favorite, reference, manufacturer, device type (badge),
  power range, sales price, image.
- **Search** — searchable fields (name/reference, manufacturer, device type,
  power from/to); a **Power (kW/h)** band filter (Up to 4, 4-8, 8-12, 12 and
  more); Archived; Group By (Device Type, Manufacturer); and a **Device Type**
  search panel with counters.
- **Form** — chatter; Documents and Variants smart buttons; title + image;
  main groups (reference, manufacturer, sales price / device type, power
  from-to); notebook with **Attributes & Variants**, **Suppliers**,
  **Agents** and **Compatible Products**; description.
- **Device Type** list/form — name and description.
- **Actions** — `action_product_template_eddb` (`list,kanban,form`),
  `action_product_template_eddb_device_type` (`list,form`).

### Product Compatibility (`compatibility_view.xml`)

- **List** — main product, compatibility type, compatible accessory, notes.
- **Form** — main product, compatibility type, compatible accessory, notes.
- **Search** — main product, compatible accessory, compatibility type; Group By
  (Compatibility Type, Main Product).
- **Action** — `action_product_compatibility` (`list,form`).

### Partners (`partner_view.xml`)

- **List** — avatar, name, partner type, VAT, email, phone, salesperson,
  address, country, contact statistics, tags, company, properties.
- **Kanban** — name + partner type (badge), parent, email, phone, location,
  properties, avatar.
- **Search** — searchable fields (name, partner type, email, phone, VAT, tag,
  country, salesperson, and a nested search on the device type of manufactured
  devices); filters (Manufacturers, Suppliers, Agents, With Manufactured
  Devices, Archived); Group By (Partner Type, Country, Salesperson, Company).
- **Form** — chatter; image, name, partner type, email, phone; address block;
  website, language, tags; properties; notebook with **Manufacturer Device
  List**, **Suppliers**, **Agents** and **Notes**.
- **Action** — `action_res_partner_eddb` (`kanban,list,form`).

### Menus (`menu_view.xml`)

```text
Energy Device DB
├── Energy Device Partner
└── Settings
    ├── Energy Device Type
    └── Product Compatibility
```

## Security

- **Groups** (`data/groups.xml`): `group_eddb_admins` (EDDB Admins),
  `group_eddb_suppliers_agents` (EDDB Suppliers/Agents).
- **Access rights** (`security/ir.access.csv`, Odoo 20 `ir.access`):
  - EDDB Admins — full CRUD on all models.
  - EDDB Suppliers/Agents — read-only.
  - Portal users — read-only.

## Notes

- Odoo 20 conventions are used throughout: `<list>` (not `<tree>`), no
  `attrs`/`states`, `models.Constraint` for SQL constraints, and the
  `<chatter/>` element for the chatter.
- The Matter/DSL data model and views live in the companion plugin module
  `nexus_energy_device_nexus_bridge`.

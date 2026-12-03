I'll start by exploring the workspace structure, the new module folder, and locating the `website_sale` module source.

Let me read the workspace's `AGENTS.md` (referenced by project rules) and the new module's existing files, while locating the Odoo `website_sale` source.

The module's `__manifest__.py` looks like a copy of `website_sale`'s (name "eCommerce"). Let me verify the module files and check its dependencies.

Confirmed — the new module folder currently holds a partial copy of `website_sale` (the manifest, `const.py`, `utils.py`, `__init__.py` are all website_sale's). Let me verify the full folder tree and map the `website_sale` module structure.

Now let me read the core cart controllers and models. I'll check sizes first to read efficiently.

Let me read the primary cart controller and the variant controller in full.

Now let me read the core `cart.py` sections - the cart rendering, add_to_cart, and update_cart methods.

Now let me examine the `sale.order` cart model methods and where `request.cart` / session persistence lives.

Found it — `request.cart` is a lazy proxy set in `ir_http`. Let me read the website-side cart session logic.

Now the `sale.order` cart mutation methods. Let me read `_cart_add`, `_cart_update_line_quantity`, and `cart_quantity`.

Now let me locate the key QWeb templates: cart drawer/header widget, cart lines, product grid, and product detail.

Let me find the cart drawer/offcanvas widget and the product grid templates, plus the main shop/product routes.

Let me identify the main shop/product page routes and read the key route definitions.

Let me locate the cart summary widget and notification templates, and check the JS cart service.

Let me read the client-side cart service and check the JS notification/header widget files.

Let me ground the recommendations by checking the existing `product.template.eddb` model in the workspace.

Important finding: `product.template.eddb` uses delegation inheritance over `product.template`. Let me read that model fully.

Let me quickly check the visitor/abandoned-cart tracking and the delivery/payment bloat files.

Let me confirm the `cart_quantity` field and `website_order_line` definitions on `sale.order`.

I have everything I need. Here's the analysis.

All `website_sale` paths below are relative to `20_workspace/20.0/addons/website_sale/`. The new module lives at `20_workspace/odoo_moduls/website_energy_device_db/`.

---

## 0. First, two things about your new module folder

1. **The folder currently holds a partial copy of `website_sale`, and it will not load.** It contains only `__manifest__.py`, `__init__.py`, `const.py`, `utils.py`, `README.md`. But `__init__.py` does `from . import controllers, models, report`, none of which exist. The manifest is also literally `website_sale`'s manifest (`"name": "eCommerce"`) with `nexus_energy_device_db` swapped in for the standard deps. You have a decision to make up front:
   - **Copy-and-prune** (keep the tree, strip files) — fast but drags in `PaymentPortal`, `delivery`, `payment`, etc.
   - **Build clean** (recommended) — create your own small `controllers/`, `models/`, `templates/`, and depend on `website_sale` (or even just `website` + `sale`) so you inherit the machinery instead of re-implementing it.
2. **`product.template.eddb` uses delegation inheritance** (`_inherits = {'product.template': 'product_tmpl_id'}` in `odoo_moduls/nexus_energy_device_db/models/product_template_eddb.py:48`). This is the single most important fact for this project: **every EDDB device already *is* backed by a real `product.template` / `product.product` record.** So `sale.order.line` does not need a new relation — you point it at the delegated `product.product`, and the entire `website_sale` cart stack works unchanged. Your "adaptation" is mostly a thin **EDDB → `product.product` resolver** plus your own URLs/views/theme, not a re-implementation of the cart.

---

## 1. Cart Session & State Management

**A cart is just a `sale.order` in `draft` state** (a quotation), not a dedicated model. Website state lives on it via `website_id` (`models/sale_order.py:29`) and computed `cart_quantity` / `website_order_line` (`models/sale_order.py:59`, `:74`).

**Where session state lives**
- `models/website.py:19` — `CART_SESSION_CACHE_KEY = "sale_order_id"` (also `FISCAL_POSITION_…`, `PRICELIST_…`).
- Session keys: `sale_order_id` (the draft SO id) and `website_sale_cart_quantity` (for the header badge; avoids a DB hit per page).
- `models/ir_http.py:24` — during `_frontend_pre_dispatch`, `request.cart = lazy(website._get_and_cache_current_cart)`. So `request.cart` is a **lazy sudoed `sale.order`** available everywhere frontend.

**The core resolver — `website._get_and_cache_current_cart()` (`models/website.py:842`)**
1. If `sale_order_id` in session → browse it.
2. Validate: state must be `draft`, not partially paid, and `website_id == self`, else `sale_reset()` and drop it.
3. **Logged-in user:** if the cart's `partner_id` differs, rebind with `_update_address(...)` so prices/fiscal position recompute.
4. **Guest / no cart:** search an **abandoned draft order** for the logged-in partner on this website (`partner_id`, `website_id`, `state='draft'`), skip it if a transaction is pending/paid, else resurrect it (`_verify_cart()`). Guests have no partner match, so they just get whatever `sale_order_id` their cookie holds.
5. Cache `sale_order_id` back into the session.

**Creation — `website._create_cart()` (`models/website.py:719`)** + `_prepare_sale_order_values()` (`:742`): creates the SO as `SUPERUSER_ID` with `company_id`, `partner_id`, `pricelist_id` (from `request.pricelist`), `team_id`, `website_id`; stores id in session and sets `request.cart`.

**Teardown — `website.sale_reset()` (`models/website.py:934`)**: pops `sale_order_id`, `website_sale_cart_quantity`, pricelist and fiscal-position keys.

**So guest vs. logged-in = same `sale.order` draft, keyed by the session cookie.** The only real difference is abandoned-cart resurrection and partner rebinding for authenticated users.

```mermaid
flowchart TD
    A[Frontend request] --> B[ir_http: request.cart = lazy]
    B --> C{session has sale_order_id?}
    C -- yes --> D[Browse SO]
    D --> E{draft and same website and not partially paid?}
    E -- no --> F[sale_reset and drop]
    E -- yes --> G{logged in and partner differs?}
    G -- yes --> H[_update_address rebind]
    C -- no --> I{logged in?}
    I -- yes --> J[Search abandoned draft SO for partner]
    J --> K[resurrect or empty]
    I -- no --> K[empty cart]
    G -- no --> L[return cart]
    H --> L
    K --> L
```

Optional (likely bloat for you): abandoned-cart recovery cron `data/ir_cron_data.xml` → `ir_cron_send_abandoned_email` → `website._cron_send_abandoned_cart_email`, and `cart_recovery_email_sent` on the SO.

---

## 2. Key Controllers

### Cart mutations — `controllers/cart.py`, `class Cart(PaymentPortal)`

| Route | Method | Purpose |
|---|---|---|
| `GET /shop/cart` | `cart()` (`cart.py:19`) | Render cart page (`website_sale.cart`); also handles abandoned-cart revival via `?id=…&access_token=…`. |
| `POST /shop/cart/add` (jsonrpc, public) | `add_to_cart()` (`cart.py:91`) | **Add item/variant.** Calls `order._cart_add(...)`, then builds notification payload. |
| `POST /shop/cart/update` (jsonrpc, public) | `update_cart()` (`cart.py:332`) | **Update qty / remove** (`quantity <= 0` deletes). Calls `order._cart_update_line_quantity(line_id, qty)`. |
| `POST /shop/cart/quick_add` (jsonrpc, `auth="user"`) | `quick_add()` (`cart.py:273`) | Add + re-render cart summary/reorder widgets. |

Helpers you'll likely keep: `_get_updated_cart_page_values()` (`cart.py:365`, re-renders `website_sale.cart_lines` + `website_sale.total`), `_get_cart_notification_information()` (`:490`), `_prepare_order_history()` (`:401`).

### Variant / price lookups — `controllers/variant.py`
- `POST /website_sale/get_combination_info` (`variant.py:15`) → `product.template._get_combination_info(...)`.
- `POST /website_sale/get_attribute_images` (`variant.py:109`), `POST /sale/create_product_variant` (`variant.py:123`).

### Shop & product pages — `controllers/main.py`, `class WebsiteSale`
- `shop()` (`main.py:301`, decorator) routes: `SHOP_PATH` = `/shop` (from `const.py:407`), `/shop/page/<int:page>`, plus category routes from `_get_category_routes()`; renders `website_sale.products`.
- `product()` (`main.py:736`) routes: `/shop/<model('product.template'):product>`, `/shop/<model('product.public.category'):category>/<model('product.template'):product>`, `/shop/product/<model('product.template'):product>`; renders `website_sale.product`.
- `shop_reload()` (`main.py:728`) → `/shop/reload` (jsonrpc AJAX filtering).

### The actual mutation logic lives on the model — `models/sale_order.py`
- `_cart_add(product_id, quantity, uom_id, **kwargs)` (`sale_order.py:515`) — find existing line (`_cart_find_product_line`, `:576`) and add, else `_verify_updated_quantity()` (`:706`) + `_create_new_cart_line()`.
- `_cart_update_line_quantity(line_id, quantity, **kwargs)` (`sale_order.py:636`) — verify, set qty, delete when `<= 0`.
- `_verify_cart_after_update()` (`:954`), `_cart_accessories()` (`:980`), `_has_blocking_alerts()` (`:1428`), `_check_not_partially_paid()`.

**Adaptation for EDDB:** every one of these takes a **`product.product` id**. Because `product.template.eddb` delegates to `product.template`, resolve `eddb.product_tmpl_id.product_variant_id` (or `product.product` linked to it) and reuse `_cart_add` / `_cart_update_line_quantity` verbatim. Two clean options:
- **(a) Subclass & override the model methods** in your module (e.g. override `_cart_add` on `sale.order` to accept an `eddb_id`, or add `product.template.eddb._prepare_cart_values()`), keeping `website_sale` routes.
- **(b) Own routes** (`/eddb/quote/add`, `/eddb/quote/update`, `/eddb/quote`) that do the EDDB→`product.product` resolution and then call the inherited `_cart_add`/`_cart_update_line_quantity`. Prefer this if URLs matter.

---

## 3. Essential QWeb Views & Snippets

| What | Template id | File |
|---|---|---|
| **Header cart counter** (badge + link) | `website_sale.header_cart_link` | `templates/website_templates.xml:4` (reads `request.session['website_sale_cart_quantity']` or `request.cart.cart_quantity`) |
| Header injection into each theme | `template_header_default`, `…_mobile`, `…_hamburger`, `…_stretch`, `…_vertical`, `…_search`, `…_sales_one..four`, `…_boxed` | `templates/website_templates.xml:239-502` |
| **Cart page** | `website_sale.cart` | `templates/checkout/cart_templates.xml:311` |
| **Cart line items** | `website_sale.cart_lines` | `templates/checkout/cart_templates.xml:33` |
| Cart line qty control | `website_sale.cart_lines_quantity` | `cart_templates.xml:166` |
| Cart line price | `website_sale.cart_lines_price` | `cart_templates.xml:252` |
| Cart line product link | `website_sale.cart_line_product_link` | `cart_templates.xml:5` |
| **Cart summary widget (right rail)** | `website_sale.shorter_cart_summary`, `website_sale.cart_summary_content` | `templates/checkout/checkout_templates.xml:300`, `:329` |
| **Mobile cart drawer (offcanvas)** | `#o_cart_summary_offcanvas` inside `website_sale.checkout_layout` | `templates/checkout/checkout_templates.xml:256` (layout at `:157`) |
| Cart total block | `website_sale.total` | `templates/checkout/checkout_templates.xml:403` |
| Reorder history sidebar | `website_sale.quick_reorder_history` / `_sidebar` / `_button` | `cart_templates.xml:389` / `:367` / `:346` |
| **Product grid (shop listing)** | `website_sale.products` | `templates/shop_page_templates.xml:115` |
| Product tile / card | `website_sale.products_item`, `product_image_and_ribbon`, `product_title_and_details`, `shop_product_buttons` | `templates/product_tile_templates.xml:7`, `:109`, `:167`, `:232` |
| Sort / categories / filters | `website_sale.sort`, `products_categories*`, `filter_*_attributes` | `templates/shop_page_templates.xml:543`, `:581`, `:586+` |
| Filter offcanvas | `website_sale.o_wsale_offcanvas` | `templates/shop_page_templates.xml:945` |
| **Product detail page** | `website_sale.product` | `templates/product_page_templates.xml:13` |
| Product detail title / price / CTA (add-to-cart, buy-now) | `website_sale.product_title` (484), `product_price` (1016), `cta_wrapper` (532) | `templates/product_page_templates.xml` |
| Variant selector | `website_sale.variants` | `templates/product_page_templates.xml:178` |
| Image gallery | `website_sale.shop_product_images` (1116), `shop_product_carousel` (1170), `shop_product_grid` (1266) | `templates/product_page_templates.xml` |

**Client-side widget** (the "drawer"/toast + badge update):
- `static/src/js/cart_service.js` — `CartService` (registry service `cartService`). Key methods: `add()` (`:123`, posts to `/shop/cart/add`), `_makeRequest()` (`:469`), `_updateCartIcon()` (`:525`), `_showCartNotification()` (`:552`).
- `static/src/js/cart_notification/…` — `cart_notification_container/`, `item_added_notification/`, `warning_notification/` (JS + XML).
- `static/src/xml/website_sale.xml` — the header/cart QWeb in JS.

---

## 4. Bloat to Explicitly Exclude

Because `Cart` extends `PaymentPortal` and the manifest depends on `website_payment` / `delivery` / `digest` / `website_mail` / `portal_rating`, a straight copy drags all of this in. Strip:

**Payment acquirers & online payment**
- `controllers/payment.py` (all), `models/payment_transaction.py`.
- `templates/checkout/payment_templates.xml`; the `PaymentPortal` base class of `Cart` (`cart.py:17`); `_get_express_shop_payment_values()` (`cart.py:297`).
- Routes `/shop/payment`, `/shop/payment/transaction/...`, `/shop/payment/validate` (`main.py:1774`), `_express_checkout_route` / `_express_checkout_delivery_route`.
- Dependencies `website_payment`, `payment`; `minor_amount`/`payment_utils` usages.

**Checkout wizard / steps / addresses / confirmation**
- `templates/checkout/checkout_templates.xml` (`checkout_layout`, step nav), `address_templates.xml`, `extra_info_templates.xml`, `confirmation_templates.xml`.
- `controllers/main.py` checkout routes: `/shop/checkout`, `/shop/address`, `/shop/update_address` (`:1638`), `/shop/confirm_order`, `/shop/extra_info`.
- `models/website_checkout_step.py`, `models/website_checkout_alert_mixin.py`, `data/website_checkout_step_data.xml`.
- `_is_cart_ready_for_checkout/_payment/_delivery` (`sale_order.py:1277`, `:1327`, `:1348`).

**Shipping / delivery integration**
- `controllers/delivery.py`, `models/delivery_carrier.py`, `views/delivery_carrier_views.xml`, `static/src/scss/website_sale_delivery.scss`.
- SO methods `_set_delivery_method` (`sale_order.py:1165`), `_get_delivery_methods` (`:1195`), `_has_deliverable_products` (`:1125`), `_get_amount_total_excluding_delivery` (`:288`).
- Dependency `delivery`.

**Automated invoicing / accounting**
- `models/account_move.py`, `models/withdrawal_request.py`, `report/sale_report_views.xml`, `views/account_move_views.xml`.
- Order-confirmation / invoice posting paths (`action_confirm`, mail templates in `data/mail_template_data.xml`), `_cron_send_order_rating_emails`.

**Other feature bloat (not asked, but easy to drop)**
- Wishlist: `controllers/wishlist.py`, `models/product_wishlist.py`, `templates/wishlist_templates.xml`, wishlist JS/SCSS.
- Comparison: `controllers/comparison.py`, `templates/comparison_templates.xml`, `static/src/js/product_row/*`, `product_comparison_bottom_bar/*`.
- Google Merchant Center / product feeds: `controllers/product_feed.py`, `models/product_feed.py`, `templates/gmc_templates.xml`, `const.py` `GMC_*`.
- Donations: `controllers/donation.py`, `templates/snippets/s_donation.xml`.
- Combo & product configurators: `controllers/combo_configurator.py`, `controllers/product_configurator.py`, `models/product_combo.py`, configurator templates/SCSS.
- Website-builder snippets/tours, digest, mail templates/crons, portal rating/reviews, pricelists, ribbons, packaging, reorder, `models/website_snippet_filter.py`.

**Keeping:** `controllers/cart.py` (minus payment bits), `controllers/variant.py` (only if you support variants), the model methods in §2, and the templates in §3. If you build clean on top of `website_sale`, you inherit all of the above for free and only override what differs — which is usually the least-effort path given the `_inherits` design.

---

### Suggested next step
Given the delegation setup, my recommendation is: **depend on `website_sale`**, then in your module (1) add a small `product.template.eddb` helper that resolves to the delegated `product.product` and returns cart-ready values, (2) override the `shop`/`product`/`add_to_cart`/`update_cart` routes (or add `/eddb/...` aliases) to filter on EDDB records, and (3) re-theme the §3 templates. That avoids re-implementing session management entirely.

Want me to (a) fix the broken `__manifest__.py`/`__init__.py` so the module at least loads, and/or (b) write this analysis into `odoo_moduls/website_energy_device_db/docs/analysis.md` for your PRD flow?

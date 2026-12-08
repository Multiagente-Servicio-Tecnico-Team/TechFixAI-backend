-- Narrow profile and unit-price fields while keeping international dialing prefixes separate.
-- This migration intentionally refuses to truncate existing data.
BEGIN;

ALTER TABLE public.users ADD COLUMN IF NOT EXISTS phone_prefix character varying(4) DEFAULT '+51';
ALTER TABLE public.customers ADD COLUMN IF NOT EXISTS phone_prefix character varying(4) DEFAULT '+51';
ALTER TABLE public.suppliers ADD COLUMN IF NOT EXISTS phone_prefix character varying(4) DEFAULT '+51';

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM public.users WHERE char_length(email) > 50 OR char_length(name) > 100 OR (last_name IS NOT NULL AND char_length(last_name) > 100))
       OR EXISTS (SELECT 1 FROM public.customers WHERE char_length(display_name) > 100 OR (email IS NOT NULL AND char_length(email) > 50))
       OR EXISTS (SELECT 1 FROM public.suppliers WHERE char_length(name) > 100 OR (contact_name IS NOT NULL AND char_length(contact_name) > 100) OR (contact_email IS NOT NULL AND char_length(contact_email) > 50))
       OR EXISTS (SELECT 1 FROM public.quotes WHERE (customer_name_snapshot IS NOT NULL AND char_length(customer_name_snapshot) > 100) OR (customer_email_snapshot IS NOT NULL AND char_length(customer_email_snapshot) > 50))
       OR EXISTS (SELECT 1 FROM public.sales_orders WHERE char_length(customer_name_snapshot) > 100 OR (customer_email_snapshot IS NOT NULL AND char_length(customer_email_snapshot) > 50))
       OR EXISTS (SELECT 1 FROM public.tickets WHERE contact_name IS NOT NULL AND char_length(contact_name) > 100)
       OR EXISTS (SELECT 1 FROM public.supplier_purchases WHERE char_length(supplier_name_snapshot) > 100)
       OR EXISTS (SELECT 1 FROM public.logistics_records WHERE recipient_name IS NOT NULL AND char_length(recipient_name) > 100) THEN
        RAISE EXCEPTION 'Migration 020: existen nombres o correos que exceden los nuevos límites (100/50). Corrígelos antes de aplicar la migración.';
    END IF;

    IF EXISTS (SELECT 1 FROM public.users WHERE NOT (regexp_replace(phone, '\D', '', 'g') ~ '^(51[0-9]{9}|56[0-9]{9}|57[0-9]{10}|52[0-9]{10})$'))
       OR EXISTS (SELECT 1 FROM public.customers WHERE NOT (regexp_replace(phone, '\D', '', 'g') ~ '^(51[0-9]{9}|56[0-9]{9}|57[0-9]{10}|52[0-9]{10}|[0-9]{9,10})$'))
       OR EXISTS (SELECT 1 FROM public.suppliers WHERE phone IS NOT NULL AND phone <> '' AND NOT (regexp_replace(phone, '\D', '', 'g') ~ '^((51|56)[0-9]{9}|(57|52)[0-9]{10}|[0-9]{7,10})$'))
       OR EXISTS (SELECT 1 FROM public.tickets WHERE contact_phone IS NOT NULL AND NOT (regexp_replace(contact_phone, '\D', '', 'g') ~ '^(51[0-9]{9}|56[0-9]{9}|57[0-9]{10}|52[0-9]{10}|[0-9]{9,10})$')) THEN
        RAISE EXCEPTION 'Migration 020: existen teléfonos no compatibles con los prefijos admitidos o con el máximo de 10 dígitos locales.';
    END IF;

    IF EXISTS (SELECT 1 FROM public.suppliers WHERE delivery_lead_days IS NOT NULL AND NOT (delivery_lead_days BETWEEN 1 AND 999)) THEN
        RAISE EXCEPTION 'Migration 020: existen plazos de entrega fuera del rango 1..999 días.';
    END IF;

    IF EXISTS (SELECT 1 FROM public.spare_parts WHERE unit_price > 9999.99)
       OR EXISTS (SELECT 1 FROM public.inventory_reservation_items WHERE unit_price > 9999.99)
       OR EXISTS (SELECT 1 FROM public.quote_details WHERE unit_price > 9999.99)
       OR EXISTS (SELECT 1 FROM public.sales_order_items WHERE unit_price > 9999.99)
       OR EXISTS (SELECT 1 FROM public.purchase_order_items WHERE unit_cost > 9999.99)
       OR EXISTS (SELECT 1 FROM public.supplier_purchase_items WHERE unit_cost > 9999.99 OR discount_amount > 9999.99 OR tax_amount > 9999.99)
       OR EXISTS (SELECT 1 FROM public.quotes WHERE labor_cost > 9999.99)
       OR EXISTS (SELECT 1 FROM public.tickets WHERE advance_amount > 9999.99)
       OR EXISTS (SELECT 1 FROM public.supplier_purchases WHERE other_charges > 9999.99) THEN
        RAISE EXCEPTION 'Migration 020: existen precios o importes individuales superiores a S/ 9,999.99. Revisa esos registros antes de aplicar la migración.';
    END IF;

    IF EXISTS (SELECT 1 FROM public.accounting_entry_lines WHERE debit > 99999.99 OR credit > 99999.99) THEN
        RAISE EXCEPTION 'Migration 020: existen importes de Debe/Haber superiores a S/ 99,999.99. Revisa esos asientos antes de aplicar la migración.';
    END IF;
END $$;

-- Split stored E.164 numbers into a local number (maximum 10 digits) and its country prefix.
UPDATE public.users SET
    phone_prefix = CASE WHEN regexp_replace(phone, '\D', '', 'g') LIKE '56%' AND length(regexp_replace(phone, '\D', '', 'g')) = 11 THEN '+56'
                        WHEN regexp_replace(phone, '\D', '', 'g') LIKE '57%' AND length(regexp_replace(phone, '\D', '', 'g')) = 12 THEN '+57'
                        WHEN regexp_replace(phone, '\D', '', 'g') LIKE '52%' AND length(regexp_replace(phone, '\D', '', 'g')) = 12 THEN '+52' ELSE '+51' END,
    phone = CASE WHEN regexp_replace(phone, '\D', '', 'g') LIKE '51%' AND length(regexp_replace(phone, '\D', '', 'g')) = 11 THEN substring(regexp_replace(phone, '\D', '', 'g') FROM 3)
                 WHEN regexp_replace(phone, '\D', '', 'g') LIKE '56%' AND length(regexp_replace(phone, '\D', '', 'g')) = 11 THEN substring(regexp_replace(phone, '\D', '', 'g') FROM 3)
                 WHEN regexp_replace(phone, '\D', '', 'g') LIKE '57%' AND length(regexp_replace(phone, '\D', '', 'g')) = 12 THEN substring(regexp_replace(phone, '\D', '', 'g') FROM 3)
                 WHEN regexp_replace(phone, '\D', '', 'g') LIKE '52%' AND length(regexp_replace(phone, '\D', '', 'g')) = 12 THEN substring(regexp_replace(phone, '\D', '', 'g') FROM 3)
                 ELSE regexp_replace(phone, '\D', '', 'g') END;

UPDATE public.customers SET
    phone_prefix = CASE WHEN regexp_replace(phone, '\D', '', 'g') LIKE '56%' AND length(regexp_replace(phone, '\D', '', 'g')) = 11 THEN '+56'
                        WHEN regexp_replace(phone, '\D', '', 'g') LIKE '57%' AND length(regexp_replace(phone, '\D', '', 'g')) = 12 THEN '+57'
                        WHEN regexp_replace(phone, '\D', '', 'g') LIKE '52%' AND length(regexp_replace(phone, '\D', '', 'g')) = 12 THEN '+52' ELSE '+51' END,
    phone = CASE WHEN regexp_replace(phone, '\D', '', 'g') LIKE '51%' AND length(regexp_replace(phone, '\D', '', 'g')) = 11 THEN substring(regexp_replace(phone, '\D', '', 'g') FROM 3)
                 WHEN regexp_replace(phone, '\D', '', 'g') LIKE '56%' AND length(regexp_replace(phone, '\D', '', 'g')) = 11 THEN substring(regexp_replace(phone, '\D', '', 'g') FROM 3)
                 WHEN regexp_replace(phone, '\D', '', 'g') LIKE '57%' AND length(regexp_replace(phone, '\D', '', 'g')) = 12 THEN substring(regexp_replace(phone, '\D', '', 'g') FROM 3)
                 WHEN regexp_replace(phone, '\D', '', 'g') LIKE '52%' AND length(regexp_replace(phone, '\D', '', 'g')) = 12 THEN substring(regexp_replace(phone, '\D', '', 'g') FROM 3)
                 ELSE regexp_replace(phone, '\D', '', 'g') END;

UPDATE public.suppliers SET
    phone_prefix = CASE WHEN phone IS NULL OR phone = '' THEN NULL
                        WHEN regexp_replace(phone, '\D', '', 'g') ~ '^56[0-9]{9}$' THEN '+56'
                        WHEN regexp_replace(phone, '\D', '', 'g') ~ '^57[0-9]{10}$' THEN '+57'
                        WHEN regexp_replace(phone, '\D', '', 'g') ~ '^52[0-9]{10}$' THEN '+52' ELSE '+51' END,
    phone = CASE WHEN phone IS NULL OR phone = '' THEN NULL
                 WHEN regexp_replace(phone, '\D', '', 'g') ~ '^(51|56)[0-9]{9}$'
                   OR regexp_replace(phone, '\D', '', 'g') ~ '^(57|52)[0-9]{10}$'
                   THEN substring(regexp_replace(phone, '\D', '', 'g') FROM 3)
                 ELSE regexp_replace(phone, '\D', '', 'g') END;

UPDATE public.tickets SET contact_phone = CASE
    WHEN regexp_replace(contact_phone, '\D', '', 'g') LIKE '51%' AND length(regexp_replace(contact_phone, '\D', '', 'g')) = 11 THEN substring(regexp_replace(contact_phone, '\D', '', 'g') FROM 3)
    WHEN regexp_replace(contact_phone, '\D', '', 'g') LIKE '56%' AND length(regexp_replace(contact_phone, '\D', '', 'g')) = 11 THEN substring(regexp_replace(contact_phone, '\D', '', 'g') FROM 3)
    WHEN regexp_replace(contact_phone, '\D', '', 'g') LIKE '57%' AND length(regexp_replace(contact_phone, '\D', '', 'g')) = 12 THEN substring(regexp_replace(contact_phone, '\D', '', 'g') FROM 3)
    WHEN regexp_replace(contact_phone, '\D', '', 'g') LIKE '52%' AND length(regexp_replace(contact_phone, '\D', '', 'g')) = 12 THEN substring(regexp_replace(contact_phone, '\D', '', 'g') FROM 3)
    ELSE regexp_replace(contact_phone, '\D', '', 'g') END
WHERE contact_phone IS NOT NULL;

ALTER TABLE public.users ALTER COLUMN email TYPE character varying(50), ALTER COLUMN phone TYPE character varying(10), ALTER COLUMN name TYPE character varying(100), ALTER COLUMN last_name TYPE character varying(100), ALTER COLUMN phone_prefix SET NOT NULL, ALTER COLUMN phone_prefix SET DEFAULT '+51';
ALTER TABLE public.customers ALTER COLUMN display_name TYPE character varying(100), ALTER COLUMN phone TYPE character varying(10), ALTER COLUMN email TYPE character varying(50), ALTER COLUMN phone_prefix SET NOT NULL, ALTER COLUMN phone_prefix SET DEFAULT '+51';
ALTER TABLE public.suppliers ALTER COLUMN name TYPE character varying(100), ALTER COLUMN contact_name TYPE character varying(100), ALTER COLUMN contact_email TYPE character varying(50), ALTER COLUMN phone TYPE character varying(10), ALTER COLUMN delivery_lead_days TYPE smallint;
ALTER TABLE public.quotes ALTER COLUMN customer_name_snapshot TYPE character varying(100), ALTER COLUMN customer_email_snapshot TYPE character varying(50), ALTER COLUMN labor_cost TYPE numeric(6,2);
ALTER TABLE public.sales_orders ALTER COLUMN customer_name_snapshot TYPE character varying(100), ALTER COLUMN customer_email_snapshot TYPE character varying(50);
ALTER TABLE public.tickets ALTER COLUMN contact_name TYPE character varying(100), ALTER COLUMN contact_email TYPE character varying(50), ALTER COLUMN contact_phone TYPE character varying(10), ALTER COLUMN advance_amount TYPE numeric(6,2);
ALTER TABLE public.supplier_purchases ALTER COLUMN supplier_name_snapshot TYPE character varying(100), ALTER COLUMN other_charges TYPE numeric(6,2);
ALTER TABLE public.logistics_records ALTER COLUMN recipient_name TYPE character varying(100);

ALTER TABLE public.spare_parts ALTER COLUMN unit_price TYPE numeric(6,2);
ALTER TABLE public.inventory_reservation_items ALTER COLUMN unit_price TYPE numeric(6,2);
ALTER TABLE public.quote_details ALTER COLUMN unit_price TYPE numeric(6,2);
ALTER TABLE public.sales_order_items ALTER COLUMN unit_price TYPE numeric(6,2);
ALTER TABLE public.purchase_order_items ALTER COLUMN unit_cost TYPE numeric(6,2);
ALTER TABLE public.supplier_purchase_items ALTER COLUMN unit_cost TYPE numeric(6,2), ALTER COLUMN discount_amount TYPE numeric(6,2), ALTER COLUMN tax_amount TYPE numeric(6,2);
ALTER TABLE public.accounting_entry_lines ALTER COLUMN debit TYPE numeric(7,2), ALTER COLUMN credit TYPE numeric(7,2);

ALTER TABLE public.customers DROP CONSTRAINT IF EXISTS customers_display_name_check;
ALTER TABLE public.customers DROP CONSTRAINT IF EXISTS customers_phone_check;
ALTER TABLE public.customers ADD CONSTRAINT customers_display_name_check CHECK (char_length(btrim(display_name)) BETWEEN 2 AND 100);
ALTER TABLE public.customers ADD CONSTRAINT customers_phone_check CHECK (char_length(btrim(phone)) BETWEEN 7 AND 10);
ALTER TABLE public.customers ADD CONSTRAINT customers_phone_prefix_check CHECK (phone_prefix IN ('+51', '+56', '+57', '+52'));
ALTER TABLE public.users ADD CONSTRAINT users_phone_prefix_check CHECK (phone_prefix IN ('+51', '+56', '+57', '+52'));
ALTER TABLE public.suppliers ADD CONSTRAINT suppliers_contact_limits_check CHECK (
    char_length(name) BETWEEN 1 AND 100
    AND (contact_name IS NULL OR char_length(contact_name) <= 100)
    AND (contact_email IS NULL OR char_length(contact_email) <= 50)
    AND (phone IS NULL OR char_length(phone) BETWEEN 7 AND 10)
    AND (phone_prefix IS NULL OR phone_prefix IN ('+51', '+56', '+57', '+52'))
    AND (delivery_lead_days IS NULL OR delivery_lead_days BETWEEN 1 AND 999)
);
ALTER TABLE public.suppliers ALTER COLUMN delivery_lead_days SET DEFAULT 3;
ALTER TABLE public.tickets ADD CONSTRAINT tickets_contact_name_limit_check CHECK (contact_name IS NULL OR char_length(contact_name) BETWEEN 3 AND 100);

COMMIT;

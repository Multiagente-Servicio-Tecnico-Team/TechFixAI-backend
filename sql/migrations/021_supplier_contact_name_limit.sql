-- Limit the supplier contact name to 70 characters without truncating existing rows.
BEGIN;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM public.suppliers
        WHERE contact_name IS NOT NULL AND char_length(contact_name) > 70
    ) THEN
        RAISE EXCEPTION 'Migration 021: hay personas de contacto de proveedores con más de 70 caracteres. Corrige esos registros antes de aplicar la migración.';
    END IF;
END $$;

ALTER TABLE public.suppliers
    ALTER COLUMN contact_name TYPE character varying(70);

ALTER TABLE public.suppliers
    DROP CONSTRAINT IF EXISTS suppliers_contact_limits_check;

ALTER TABLE public.suppliers
    ADD CONSTRAINT suppliers_contact_limits_check CHECK (
        char_length(name) BETWEEN 1 AND 100
        AND (contact_name IS NULL OR char_length(contact_name) <= 70)
        AND (contact_email IS NULL OR char_length(contact_email) <= 50)
        AND (phone IS NULL OR char_length(phone) BETWEEN 7 AND 10)
        AND (phone_prefix IS NULL OR phone_prefix IN ('+51', '+56', '+57', '+52'))
        AND (delivery_lead_days IS NULL OR delivery_lead_days BETWEEN 1 AND 999)
    );

COMMIT;

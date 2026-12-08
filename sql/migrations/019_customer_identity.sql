BEGIN;

ALTER TABLE public.customers
    ADD COLUMN IF NOT EXISTS document_type character varying(3),
    ADD COLUMN IF NOT EXISTS document_number character varying(11),
    ADD COLUMN IF NOT EXISTS address text;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'customers_document_pair_check'
          AND conrelid = 'public.customers'::regclass
    ) THEN
        ALTER TABLE public.customers ADD CONSTRAINT customers_document_pair_check CHECK (
            (document_type IS NULL AND document_number IS NULL)
            OR (document_type = 'DNI' AND document_number ~ '^[0-9]{8}$')
            OR (document_type = 'RUC' AND document_number ~ '^[0-9]{11}$')
        );
    END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS ux_customers_identity_document
    ON public.customers (document_type, document_number)
    WHERE document_type IS NOT NULL AND document_number IS NOT NULL;

COMMIT;

BEGIN;

CREATE TABLE public.company_profile (
    id smallint NOT NULL DEFAULT 1,
    legal_name character varying(200) NOT NULL,
    ruc character varying(11) NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT company_profile_singleton_check CHECK (id = 1),
    CONSTRAINT company_profile_legal_name_check CHECK (char_length(btrim(legal_name)) >= 2),
    CONSTRAINT company_profile_ruc_check CHECK (ruc ~ '^[0-9]{11}$'),
    CONSTRAINT company_profile_pkey PRIMARY KEY (id)
);

COMMIT;

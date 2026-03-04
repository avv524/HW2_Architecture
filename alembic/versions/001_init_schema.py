"""init schema

Revision ID: 001
Create Date: 2026-03-01
"""
from alembic import op

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE user_role AS ENUM ('USER','SELLER','ADMIN');
        EXCEPTION WHEN duplicate_object THEN null; END $$;

        DO $$ BEGIN
            CREATE TYPE product_status AS ENUM ('ACTIVE','INACTIVE','ARCHIVED');
        EXCEPTION WHEN duplicate_object THEN null; END $$;

        DO $$ BEGIN
            CREATE TYPE order_status AS ENUM (
                'CREATED','PAYMENT_PENDING','PAID',
                'SHIPPED','COMPLETED','CANCELED'
            );
        EXCEPTION WHEN duplicate_object THEN null; END $$;

        DO $$ BEGIN
            CREATE TYPE discount_type AS ENUM ('PERCENTAGE','FIXED_AMOUNT');
        EXCEPTION WHEN duplicate_object THEN null; END $$;

        DO $$ BEGIN
            CREATE TYPE operation_type AS ENUM ('CREATE_ORDER','UPDATE_ORDER');
        EXCEPTION WHEN duplicate_object THEN null; END $$;

        CREATE TABLE IF NOT EXISTS users (
            id         BIGSERIAL    PRIMARY KEY,
            username   VARCHAR(50)  NOT NULL UNIQUE,
            password   VARCHAR(255) NOT NULL,
            role       user_role    NOT NULL DEFAULT 'USER',
            created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
        );

        CREATE TABLE IF NOT EXISTS products (
            id          BIGSERIAL      PRIMARY KEY,
            name        VARCHAR(255)   NOT NULL,
            description VARCHAR(4000),
            price       NUMERIC(12,2)  NOT NULL,
            stock       INTEGER        NOT NULL,
            category    VARCHAR(100)   NOT NULL,
            status      product_status NOT NULL DEFAULT 'ACTIVE',
            seller_id   BIGINT REFERENCES users(id),
            created_at  TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
            updated_at  TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
            CONSTRAINT chk_product_price CHECK (price > 0),
            CONSTRAINT chk_product_stock CHECK (stock >= 0)
        );

        CREATE INDEX IF NOT EXISTS idx_products_status   ON products(status);
        CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);
        CREATE INDEX IF NOT EXISTS idx_products_seller   ON products(seller_id);

        CREATE TABLE IF NOT EXISTS promo_codes (
            id               BIGSERIAL     PRIMARY KEY,
            code             VARCHAR(20)   NOT NULL UNIQUE,
            discount_type    discount_type NOT NULL,
            discount_value   NUMERIC(12,2) NOT NULL,
            min_order_amount NUMERIC(12,2) NOT NULL DEFAULT 0,
            max_uses         INTEGER       NOT NULL,
            current_uses     INTEGER       NOT NULL DEFAULT 0,
            valid_from       TIMESTAMPTZ   NOT NULL,
            valid_until      TIMESTAMPTZ   NOT NULL,
            active           BOOLEAN       NOT NULL DEFAULT TRUE
        );

        CREATE TABLE IF NOT EXISTS orders (
            id              BIGSERIAL    PRIMARY KEY,
            user_id         BIGINT       NOT NULL REFERENCES users(id),
            status          order_status NOT NULL DEFAULT 'CREATED',
            promo_code_id   BIGINT REFERENCES promo_codes(id),
            total_amount    NUMERIC(12,2) NOT NULL DEFAULT 0,
            discount_amount NUMERIC(12,2) NOT NULL DEFAULT 0,
            created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
            updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
        );

        CREATE INDEX IF NOT EXISTS idx_orders_user_id ON orders(user_id);
        CREATE INDEX IF NOT EXISTS idx_orders_status  ON orders(status);

        CREATE TABLE IF NOT EXISTS order_items (
            id             BIGSERIAL     PRIMARY KEY,
            order_id       BIGINT        NOT NULL REFERENCES orders(id),
            product_id     BIGINT        NOT NULL REFERENCES products(id),
            quantity       INTEGER       NOT NULL,
            price_at_order NUMERIC(12,2) NOT NULL,
            CONSTRAINT chk_item_quantity CHECK (quantity > 0)
        );

        CREATE TABLE IF NOT EXISTS user_operations (
            id             BIGSERIAL      PRIMARY KEY,
            user_id        BIGINT         NOT NULL REFERENCES users(id),
            operation_type operation_type NOT NULL,
            created_at     TIMESTAMPTZ    NOT NULL DEFAULT NOW()
        );

        CREATE INDEX IF NOT EXISTS idx_user_ops_user_type
            ON user_operations(user_id, operation_type, created_at DESC);
    """)


def downgrade():
    op.execute("""
        DROP TABLE IF EXISTS user_operations;
        DROP TABLE IF EXISTS order_items;
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS promo_codes;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS users;
        DROP TYPE IF EXISTS operation_type;
        DROP TYPE IF EXISTS discount_type;
        DROP TYPE IF EXISTS order_status;
        DROP TYPE IF EXISTS product_status;
        DROP TYPE IF EXISTS user_role;
    """)

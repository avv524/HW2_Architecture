from alembic import op

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE INDEX IF NOT EXISTS idx_products_status   ON products(status)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_products_category ON products(category)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_products_seller   ON products(seller_id)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_orders_user_id    ON orders(user_id)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_orders_status     ON orders(status)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_user_ops_user_type ON user_operations(user_id, operation_type, created_at DESC)")


def downgrade():
    op.execute("DROP INDEX IF EXISTS idx_user_ops_user_type")
    op.execute("DROP INDEX IF EXISTS idx_orders_status")
    op.execute("DROP INDEX IF EXISTS idx_orders_user_id")
    op.execute("DROP INDEX IF EXISTS idx_products_seller")
    op.execute("DROP INDEX IF EXISTS idx_products_category")
    op.execute("DROP INDEX IF EXISTS idx_products_status")

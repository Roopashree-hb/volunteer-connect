"""Independent NGO profiles and organization-specific volunteer restrictions."""
from alembic import op
import sqlalchemy as sa
revision = "a91f3c47b202"
down_revision = "6a74f469d16d"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("ngo_profiles",
        sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id"),primary_key=True),
        sa.Column("ngo_name",sa.String(150),nullable=False),
        sa.Column("registration_number",sa.String(100),unique=True),
        sa.Column("tagline",sa.String(255)),sa.Column("about",sa.Text()),
        sa.Column("mission",sa.Text()),sa.Column("vision",sa.Text()),
        sa.Column("email",sa.String(150)),sa.Column("phone",sa.String(20)),
        sa.Column("address",sa.Text()),sa.Column("logo",sa.String(255)),
        sa.Column("hero_image",sa.String(255)),sa.Column("website_url",sa.String(255)),
        sa.Column("facebook_url",sa.String(255)),sa.Column("instagram_url",sa.String(255)),
        sa.Column("linkedin_url",sa.String(255)),sa.Column("updated_at",sa.DateTime(),nullable=False))
    op.create_table("ngo_volunteer_blocks",
        sa.Column("ngo_id",sa.Integer(),sa.ForeignKey("users.id"),primary_key=True),
        sa.Column("volunteer_id",sa.Integer(),sa.ForeignKey("volunteers.id"),primary_key=True),
        sa.Column("created_at",sa.DateTime(),nullable=False))
    # All original events already have an owner (created_by), so no event rows need rewriting.
    op.execute("""INSERT INTO ngo_profiles
        (user_id,ngo_name,tagline,about,mission,vision,email,phone,address,logo,hero_image,website_url,facebook_url,instagram_url,linkedin_url,updated_at)
        SELECT u.id, COALESCE(s.ngo_name,u.full_name),s.tagline,s.about,s.mission,s.vision,
        COALESCE(s.email,u.email),s.phone,s.address,s.logo,s.hero_image,s.website_url,s.facebook_url,s.instagram_url,s.linkedin_url,CURRENT_TIMESTAMP
        FROM users u LEFT JOIN ngo_settings s ON s.id=1 WHERE u.role='admin'""")

def downgrade():
    raise RuntimeError("Restore the pre-upgrade backup instead of deleting NGO registrations.")

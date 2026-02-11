import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tenant import Tenant
from app.models.user import User


class TestTenantModel:
    async def test_create_tenant(self, test_session: AsyncSession):
        tenant = Tenant(
            id=uuid.uuid4(),
            name="New Tenant",
            azure_tenant_id="azure-123",
        )
        test_session.add(tenant)
        await test_session.commit()

        result = await test_session.execute(
            select(Tenant).where(Tenant.name == "New Tenant")
        )
        fetched = result.scalar_one()
        assert fetched.name == "New Tenant"
        assert fetched.azure_tenant_id == "azure-123"
        assert fetched.is_active is True

    async def test_tenant_defaults(self, test_session: AsyncSession):
        tenant = Tenant(id=uuid.uuid4(), name="Default Tenant")
        test_session.add(tenant)
        await test_session.commit()

        assert tenant.is_active is True
        assert tenant.azure_tenant_id is None


class TestUserModel:
    async def test_create_user(self, test_session: AsyncSession, test_tenant: Tenant):
        user = User(
            id=uuid.uuid4(),
            microsoft_id="ms-user-001",
            email="user@company.com",
            display_name="Test Employee",
            tenant_id=test_tenant.id,
        )
        test_session.add(user)
        await test_session.commit()

        result = await test_session.execute(
            select(User).where(User.email == "user@company.com")
        )
        fetched = result.scalar_one()
        assert fetched.display_name == "Test Employee"
        assert fetched.tenant_id == test_tenant.id
        assert fetched.is_active is True
        assert fetched.encrypted_refresh_token is None

    async def test_user_repr(self, test_user: User):
        assert "testuser@example.com" in repr(test_user)

    async def test_user_tenant_relationship(self, test_user: User, test_tenant: Tenant):
        assert test_user.tenant_id == test_tenant.id

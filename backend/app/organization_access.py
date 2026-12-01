"""Organization lifecycle checks shared by identity and background work."""
from src.database.models import PlatformOrganizationStatus


def organization_is_active(session, organization_id):
    row = session.query(PlatformOrganizationStatus.is_active).filter_by(organization_id=organization_id).first()
    return row is None or bool(row.is_active)

import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.security import verify_password
from app.db.models import Base, User, UserRole
from scripts.init_user import seed_default_users


class InitialUsersTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)()

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_seed_default_users_creates_all_three_roles_once(self):
        created = seed_default_users(self.session)
        users = {user.username: user for user in self.session.query(User).all()}

        self.assertEqual(created, ["operator", "auditor", "admin"])
        self.assertEqual(users["operator"].role, UserRole.OPERATOR)
        self.assertEqual(users["auditor"].role, UserRole.AUDITOR)
        self.assertEqual(users["admin"].role, UserRole.ADMIN)
        self.assertTrue(verify_password("operator123", users["operator"].hashed_password))
        self.assertTrue(verify_password("auditor123", users["auditor"].hashed_password))
        self.assertTrue(verify_password("admin123", users["admin"].hashed_password))
        self.assertEqual(seed_default_users(self.session), [])


if __name__ == "__main__":
    unittest.main()

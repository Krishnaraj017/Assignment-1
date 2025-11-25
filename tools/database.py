import sqlite3
from typing import List, Optional, Dict, Any
from contextlib import contextmanager
import re


class DatabaseManager:
    """Manages SQLite database operations with SQL injection protection"""

    def __init__(self, db_path: str = "users.db"):
        self.db_path = db_path
        self._initialize_db()

    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def _initialize_db(self):
        """Initialize database with users table"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    role TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Add sample data if table is empty
            cursor.execute("SELECT COUNT(*) FROM users")
            if cursor.fetchone()[0] == 0:
                sample_users = [
                    ("John Doe", "john.doe@company.com", "Developer"),
                    ("Jane Smith", "jane.smith@company.com", "Senior Developer"),
                    ("Bob Johnson", "bob.johnson@company.com", "Manager"),
                ]
                cursor.executemany(
                    "INSERT INTO users (name, email, role) VALUES (?, ?, ?)",
                    sample_users
                )

    def _sanitize_input(self, value: str) -> str:
        """Basic sanitization for user input"""
        # Remove potentially dangerous SQL keywords
        dangerous_patterns = [
            r'\bDROP\b', r'\bDELETE\b', r'\bTRUNCATE\b',
            r'\bEXEC\b', r'\bEXECUTE\b', r'--', r'/\*', r'\*/',
            r'\bUNION\b.*\bSELECT\b'
        ]

        for pattern in dangerous_patterns:
            if re.search(pattern, value, re.IGNORECASE):
                raise ValueError(
                    f"Potentially dangerous input detected: {value}")

        return value

    def create_user(self, name: str, email: str, role: str) -> Dict[str, Any]:
        """Create a new user"""
        try:
            # Sanitize inputs
            name = self._sanitize_input(name)
            email = self._sanitize_input(email)
            role = self._sanitize_input(role)

            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO users (name, email, role) VALUES (?, ?, ?)",
                    (name, email, role)
                )
                user_id = cursor.lastrowid

                return {
                    "id": user_id,
                    "name": name,
                    "email": email,
                    "role": role,
                    "message": f"User '{name}' created successfully with ID {user_id}"
                }
        except sqlite3.IntegrityError:
            raise ValueError(f"User with email '{email}' already exists")
        except Exception as e:
            raise Exception(f"Failed to create user: {str(e)}")

    def read_users(self, user_id: Optional[int] = None, email: Optional[str] = None) -> List[Dict[str, Any]]:
        """Read users from database"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            if user_id:
                cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
                result = cursor.fetchone()
                return [dict(result)] if result else []
            elif email:
                email = self._sanitize_input(email)
                cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
                result = cursor.fetchone()
                return [dict(result)] if result else []
            else:
                cursor.execute("SELECT * FROM users ORDER BY id")
                return [dict(row) for row in cursor.fetchall()]

    def update_user(self, user_id: Optional[int] = None, email: Optional[str] = None,
                    name: Optional[str] = None, new_email: Optional[str] = None,
                    role: Optional[str] = None) -> Dict[str, Any]:
        """Update user information"""
        if not (user_id or email):
            raise ValueError("Either user_id or email must be provided")

        updates = []
        params = []

        if name:
            updates.append("name = ?")
            params.append(self._sanitize_input(name))
        if new_email:
            updates.append("email = ?")
            params.append(self._sanitize_input(new_email))
        if role:
            updates.append("role = ?")
            params.append(self._sanitize_input(role))

        if not updates:
            raise ValueError("No fields to update")

        with self.get_connection() as conn:
            cursor = conn.cursor()

            if user_id:
                params.append(user_id)
                query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
            else:
                params.append(self._sanitize_input(email))
                query = f"UPDATE users SET {', '.join(updates)} WHERE email = ?"

            cursor.execute(query, params)

            if cursor.rowcount == 0:
                raise ValueError("User not found")

            return {
                "message": f"User updated successfully",
                "rows_affected": cursor.rowcount
            }

    def delete_user(self, user_id: Optional[int] = None, email: Optional[str] = None) -> Dict[str, Any]:
        """Delete a user (soft delete would be better in production)"""
        if not (user_id or email):
            raise ValueError("Either user_id or email must be provided")

        with self.get_connection() as conn:
            cursor = conn.cursor()

            if user_id:
                cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
            else:
                cursor.execute("DELETE FROM users WHERE email = ?",
                               (self._sanitize_input(email),))

            if cursor.rowcount == 0:
                raise ValueError("User not found")

            return {
                "message": "User deleted successfully",
                "rows_affected": cursor.rowcount
            }

import tempfile
import unittest
from pathlib import Path

from app import db


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_data_dir = db.DATA_DIR
        self.old_db_path = db.DB_PATH
        db.DATA_DIR = Path(self.temp_dir.name)
        db.DB_PATH = Path(self.temp_dir.name) / "test.sqlite3"
        db.init_db()

    def tearDown(self):
        db.DATA_DIR = self.old_data_dir
        db.DB_PATH = self.old_db_path
        self.temp_dir.cleanup()

    def test_messages_are_returned_oldest_first(self):
        db.save_message("user", "Привет")
        db.save_message("assistant", "Здравствуй")
        history = db.get_history()
        self.assertEqual([item["content"] for item in history], ["Привет", "Здравствуй"])

    def test_memory_can_be_saved_deduplicated_and_deleted(self):
        self.assertTrue(db.add_memory("Люблю чай"))
        self.assertFalse(db.add_memory("Люблю чай"))
        memory = db.get_memories()[0]
        self.assertEqual(memory["content"], "Люблю чай")
        self.assertTrue(db.delete_memory(memory["id"]))
        self.assertEqual(db.get_memories(), [])


if __name__ == "__main__":
    unittest.main()

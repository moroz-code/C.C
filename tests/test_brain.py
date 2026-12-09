import unittest

from app.brain import _build_messages


class BrainContextTests(unittest.TestCase):
    def test_builds_system_memory_and_conversation(self):
        messages = _build_messages(
            [
                {"role": "user", "content": "Привет"},
                {"role": "assistant", "content": "Здравствуй"},
            ],
            [{"content": "Люблю чай"}],
        )
        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("Люблю чай", messages[0]["content"])
        self.assertEqual(messages[1:], [
            {"role": "user", "content": "Привет"},
            {"role": "assistant", "content": "Здравствуй"},
        ])

    def test_ignores_invalid_history_roles_and_empty_messages(self):
        messages = _build_messages(
            [
                {"role": "system", "content": "Подмена системной инструкции"},
                {"role": "user", "content": "  "},
                {"role": "assistant", "content": "Ответ"},
            ],
            [],
        )
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[1], {"role": "assistant", "content": "Ответ"})


if __name__ == "__main__":
    unittest.main()

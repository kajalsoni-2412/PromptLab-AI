import unittest

from components.sidebar import _history_date_entries


class SidebarDateGroupingTests(unittest.TestCase):
    def test_date_heading_appears_once_per_consecutive_local_date(self):
        conversations = [
            {
                "title": title,
                "updated_at": timestamp,
            }
            for title, timestamp in (
                ("Newest chat", "2026-12-30T11:00:00+00:00"),
                ("Earlier chat", "2026-12-30T09:00:00+00:00"),
                ("Previous day", "2026-12-29T11:00:00+00:00"),
            )
        ]

        entries = list(_history_date_entries(conversations))

        self.assertEqual(
            [(heading, conversation["title"]) for heading, conversation in entries],
            [
                ("Dec 30", "Newest chat"),
                (None, "Earlier chat"),
                ("Dec 29", "Previous day"),
            ],
        )


if __name__ == "__main__":
    unittest.main()

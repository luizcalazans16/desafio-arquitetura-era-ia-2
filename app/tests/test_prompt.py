import unittest
from datetime import datetime

from assistant import config
from assistant.prompt import MANUAL, build_messages


class PromptTest(unittest.TestCase):
    def test_model_receives_current_time_after_the_stable_prefix(self):
        """A feature de 12/08 continua, e o que muda fica depois de mais de 1.024 tokens estáveis (INC-04)."""
        system = build_messages("estrela", "oi", [], None)[0]["content"]
        prefix, _, now = system.partition("Data e hora atual: ")
        self.assertTrue(prefix.startswith(MANUAL))
        self.assertGreater(len(prefix) // 4, 1024)
        age = datetime.now(config.BRT) - datetime.fromisoformat(now)
        self.assertLess(abs(age.total_seconds()), 5)


if __name__ == "__main__":
    unittest.main()

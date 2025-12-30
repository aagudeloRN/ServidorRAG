import sys
import os
import unittest

# Add rag_microservices directory to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
sys.path.insert(0, project_root)

print(f"DEBUG: sys.path[0] = {sys.path[0]}")
print(f"DEBUG: Files in services/worker: {os.listdir(os.path.join(project_root, 'services/worker'))}")

class TestWorkerStructure(unittest.TestCase):
    def test_imports(self):
        """Test that all new modules can be imported."""
        try:
            import services.worker.config as config
            print("Successfully imported config")
            import services.worker.utils.logger as logger
            print("Successfully imported logger")
            import services.worker.utils.error_handlers as error_handlers
            print("Successfully imported error_handlers")
            import services.worker.utils.db_helpers as db_helpers
            print("Successfully imported db_helpers")
            import services.worker.processors.document_processor as document_processor
            print("Successfully imported document_processor")
        except ImportError as e:
            self.fail(f"Import failed: {e}")

    def test_config_vars(self):
        import services.worker.config as config
        self.assertTrue(hasattr(config, 'DB_NAME'))
        self.assertTrue(hasattr(config, 'LLM_PROVIDER'))

if __name__ == '__main__':
    unittest.main()

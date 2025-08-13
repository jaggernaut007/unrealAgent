"""
Basic tests for the UE Agent 2 pipeline
"""

import unittest
import json
import os
from unittest.mock import patch, MagicMock
from src.prompt_parser import PromptParser, SceneGraph


class TestPromptParser(unittest.TestCase):
    
    def setUp(self):
        """Set up test fixtures."""
        self.parser = PromptParser()
        
    def test_scene_graph_validation(self):
        """Test that valid scene data passes validation."""
        valid_scene_data = {
            "rooms": [
                {
                    "id": "room_1",
                    "name": "loft",
                    "type": "loft",
                    "dimensions": {"width": 400, "length": 500, "height": 250},
                    "position": {"x": 0, "y": 0, "z": 0}
                }
            ],
            "objects": [
                {
                    "id": "table_1",
                    "name": "bedside table",
                    "type": "table",
                    "room_id": "room_1",
                    "dimensions": {"width": 50, "length": 40, "height": 75},
                    "position": {"x": 100, "y": 100, "z": 0},
                    "anchor": "floor"
                }
            ],
            "special_features": [
                {
                    "id": "skylight_1",
                    "type": "skylight",
                    "room_id": "room_1",
                    "position": {"x": 0, "y": 0, "z": 250},
                    "dimensions": {"width": 100, "length": 100, "height": 5}
                }
            ]
        }
        
        # Should not raise an exception
        sanitized = self.parser.sanitize_scene_data(valid_scene_data)
        self.assertIsInstance(sanitized, dict)
        self.assertIn("rooms", sanitized)
        self.assertIn("objects", sanitized)
        self.assertIn("special_features", sanitized)
    
    def test_invalid_scene_data(self):
        """Test that invalid scene data raises validation error."""
        invalid_scene_data = {
            "rooms": [
                {
                    "id": "room_1",
                    "name": "loft",
                    "type": "invalid_room_type",  # Invalid room type
                    "dimensions": {"width": 400, "length": 500, "height": 250},
                    "position": {"x": 0, "y": 0, "z": 0}
                }
            ],
            "objects": [],
            "special_features": []
        }
        
        # Should raise ValueError due to invalid room type
        with self.assertRaises(ValueError) as context:
            self.parser.sanitize_scene_data(invalid_scene_data)
        
        # Check that the error message mentions validation
        self.assertIn("validation failed", str(context.exception).lower())


class TestSceneJsonStructure(unittest.TestCase):
    
    def test_scene_json_schema(self):
        """Test that the scene JSON schema is valid."""
        schema_path = "config/scene_schema.json"
        self.assertTrue(os.path.exists(schema_path))
        
        with open(schema_path, 'r') as f:
            schema = json.load(f)
            
        # Check required top-level properties
        self.assertIn("properties", schema)
        self.assertIn("rooms", schema["properties"])
        self.assertIn("objects", schema["properties"])
        self.assertIn("special_features", schema["properties"])


if __name__ == "__main__":
    unittest.main()

"""
Prompt Parser Module
Converts natural language prompts into structured scene graph JSON using OpenAI GPT-4.
"""

import json
import os
from typing import Dict, Any, List, Literal
from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, ValidationError

# Load environment variables
load_dotenv()

class RoomDimensions(BaseModel):
    width: float
    length: float
    height: float

class Position(BaseModel):
    x: float
    y: float
    z: float

class Room(BaseModel):
    id: str
    name: str
    type: Literal["bedroom", "kitchen", "livingroom", "bathroom", "loft", "office"]
    dimensions: RoomDimensions
    position: Position

class Object(BaseModel):
    id: str
    name: str
    type: Literal["bed", "table", "chair", "lamp", "sofa", "desk", "bookshelf", "cabinet"]
    parent_id: str = None
    room_id: str
    dimensions: RoomDimensions
    position: Position
    anchor: Literal["floor", "ceiling", "wall_north", "wall_south", "wall_east", "wall_west", "parent_top", "parent_side"] = "floor"

class SpecialFeature(BaseModel):
    id: str
    type: Literal["skylight", "window", "door", "fireplace"]
    room_id: str
    position: Position
    dimensions: RoomDimensions

class SceneGraph(BaseModel):
    rooms: List[Room]
    objects: List[Object]
    special_features: List[SpecialFeature]

class PromptParser:
    def __init__(self):
        self.client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.default_dimensions = {
            'room_width': float(os.getenv('DEFAULT_ROOM_WIDTH', 400)),
            'room_length': float(os.getenv('DEFAULT_ROOM_LENGTH', 500)),
            'room_height': float(os.getenv('DEFAULT_ROOM_HEIGHT', 250)),
            'table_height': float(os.getenv('DEFAULT_TABLE_HEIGHT', 75))
        }

    def get_function_schema(self) -> Dict[str, Any]:
        """Define the function schema for OpenAI function calling."""
        return {
            "name": "create_scene_graph",
            "description": "Create a structured scene graph from room and object descriptions",
            "parameters": {
                "type": "object",
                "properties": {
                    "rooms": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string", "description": "Unique identifier for the room"},
                                "name": {"type": "string", "description": "Descriptive name of the room"},
                                "type": {"type": "string", "enum": ["bedroom", "kitchen", "livingroom", "bathroom", "loft", "office"]},
                                "dimensions": {
                                    "type": "object",
                                    "properties": {
                                        "width": {"type": "number", "description": "Width in cm"},
                                        "length": {"type": "number", "description": "Length in cm"},
                                        "height": {"type": "number", "description": "Height in cm"}
                                    },
                                    "required": ["width", "length", "height"]
                                },
                                "position": {
                                    "type": "object",
                                    "properties": {
                                        "x": {"type": "number"},
                                        "y": {"type": "number"},
                                        "z": {"type": "number"}
                                    },
                                    "required": ["x", "y", "z"]
                                }
                            },
                            "required": ["id", "name", "type", "dimensions", "position"]
                        }
                    },
                    "objects": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"},
                                "name": {"type": "string"},
                                "type": {"type": "string", "enum": ["bed", "table", "chair", "lamp", "sofa", "desk", "bookshelf", "cabinet"]},
                                "parent_id": {"type": ["string", "null"], "description": "ID of parent object if attached"},
                                "room_id": {"type": "string", "description": "ID of the room this object belongs to"},
                                "dimensions": {
                                    "type": "object",
                                    "properties": {
                                        "width": {"type": "number"},
                                        "length": {"type": "number"},
                                        "height": {"type": "number"}
                                    },
                                    "required": ["width", "length", "height"]
                                },
                                "position": {
                                    "type": "object",
                                    "properties": {
                                        "x": {"type": "number"},
                                        "y": {"type": "number"},
                                        "z": {"type": "number"}
                                    },
                                    "required": ["x", "y", "z"]
                                },
                                "anchor": {"type": "string", "enum": ["floor", "ceiling", "wall_north", "wall_south", "wall_east", "wall_west", "parent_top", "parent_side"]}
                            },
                            "required": ["id", "name", "type", "room_id", "dimensions", "position"]
                        }
                    },
                    "special_features": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "string"},
                                "type": {"type": "string", "enum": ["skylight", "window", "door", "fireplace"]},
                                "room_id": {"type": "string"},
                                "position": {
                                    "type": "object",
                                    "properties": {
                                        "x": {"type": "number"},
                                        "y": {"type": "number"},
                                        "z": {"type": "number"}
                                    },
                                    "required": ["x", "y", "z"]
                                },
                                "dimensions": {
                                    "type": "object",
                                    "properties": {
                                        "width": {"type": "number"},
                                        "length": {"type": "number"},
                                        "height": {"type": "number"}
                                    },
                                    "required": ["width", "length", "height"]
                                }
                            },
                            "required": ["id", "type", "room_id", "position", "dimensions"]
                        }
                    }
                },
                "required": ["rooms", "objects", "special_features"]
            }
        }

    def parse_prompt(self, prompt: str) -> Dict[str, Any]:
        """
        Parse a natural language prompt into a structured scene graph.
        
        Args:
            prompt: Natural language description of the scene
            
        Returns:
            Dictionary containing structured scene data
        """
        system_message = f"""
        You are an expert interior designer and 3D scene parser. Convert natural language descriptions 
        into structured scene graphs for Unreal Engine 5.

        Use these default dimensions when not specified:
        - Room: {self.default_dimensions['room_width']}cm x {self.default_dimensions['room_length']}cm x {self.default_dimensions['room_height']}cm
        - Table height: {self.default_dimensions['table_height']}cm
        - Bed: 200cm x 160cm x 50cm
        - Chair: 50cm x 50cm x 80cm
        - Lamp: 30cm x 30cm x 60cm
        - Sofa: 180cm x 80cm x 75cm

        Position objects logically:
        - Place room at origin (0,0,0)
        - Position furniture relative to room center
        - Ensure objects don't overlap
        - Use anchor points for object relationships (lamp on table = parent_top)

        For the prompt: "{prompt}"
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": system_message},
                    {"role": "user", "content": prompt}
                ],
                functions=[self.get_function_schema()],
                function_call={"name": "create_scene_graph"}
            )

            if response.choices[0].message.function_call:
                scene_data = json.loads(response.choices[0].message.function_call.arguments)
                return self.sanitize_scene_data(scene_data)
            else:
                raise ValueError("No function call returned from OpenAI")

        except Exception as e:
            raise Exception(f"Failed to parse prompt: {str(e)}")

    def sanitize_scene_data(self, scene_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and sanitize the scene data with defaults.
        
        Args:
            scene_data: Raw scene data from LLM
            
        Returns:
            Sanitized and validated scene data
        """
        try:
            # Validate using Pydantic model
            scene_graph = SceneGraph(**scene_data)
            return scene_graph.model_dump()
        except ValidationError as e:
            raise ValueError(f"Scene data validation failed: {str(e)}")

    def save_scene_json(self, scene_data: Dict[str, Any], output_path: str) -> None:
        """Save scene data to JSON file."""
        with open(output_path, 'w') as f:
            json.dump(scene_data, f, indent=2)
        print(f"Scene data saved to {output_path}")


if __name__ == "__main__":
    # Demo usage
    parser = PromptParser()
    demo_prompt = "Give me a cosy loft with a skylight and put a rocket-shaped lamp on the bedside table."
    
    try:
        scene_data = parser.parse_prompt(demo_prompt)
        parser.save_scene_json(scene_data, "scene.json")
        print("Demo scene generated successfully!")
    except Exception as e:
        print(f"Error: {e}")

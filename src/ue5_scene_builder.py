"""
Unreal Engine 5 Scene Builder
Headless script to build UE5 scenes from JSON scene graphs.
"""

import json
import os
import sys
import unreal
from typing import Dict, Any, List, Tuple

def load_env_vars():
    """Load environment variables from .env file"""
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    env_vars = {}
    
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    # Remove quotes if present
                    value = value.strip('"').strip("'")
                    env_vars[key.strip()] = value
    
    return env_vars


class UE5SceneBuilder:
    def __init__(self):
        """Initialize the UE5 Scene Builder."""
        # Load environment variables
        env_vars = load_env_vars()
        
        # Use modern UE5 subsystem access methods
        self.editor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.editor_asset_subsystem = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
        self.level_editor_subsystem = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        # Get the current editor world using the standard approach
        self.world = unreal.EditorLevelLibrary.get_editor_world()
        
        # Basic shape asset paths
        self.cube_asset = "/Engine/BasicShapes/Cube"
        self.plane_asset = "/Engine/BasicShapes/Plane"
        
        # Initialize greybox material system
        self.material_library = {}  # Cache for grey-box materials
        self.create_greybox_materials()  # Initialize grey-box materials
        
        # Configure project-specific paths
        self.ue_project_path = env_vars.get('UE_PROJECT_PATH')
        if self.ue_project_path:
            # Extract project name from .uproject file path
            project_name = os.path.splitext(os.path.basename(self.ue_project_path))[0]
            self.level_path = f"/Game/Maps/BlockOut"
            print(f"Using project: {project_name}")
            print(f"Level will be saved to: {self.level_path}")
        else:
            # Fallback to default
            self.level_path = "/Game/Maps/BlockOut"
            print("No UE_PROJECT_PATH specified, using default level path")
        
    def create_greybox_materials(self):
        """Create and cache grey-box materials for different object types."""
        print("Initializing greybox materials...")
        
        # Define grey-box color palette - classic UE grey-boxing colors
        greybox_colors = {
            'wall': (0.7, 0.7, 0.7),      # Light grey for walls
            'floor': (0.5, 0.5, 0.5),     # Medium grey for floors  
            'ceiling': (0.8, 0.8, 0.8),   # Lighter grey for ceilings
            'object': (0.6, 0.6, 0.6),    # Standard grey for objects
            'door': (0.4, 0.4, 0.4),      # Darker grey for doors
            'window': (0.9, 0.9, 0.9),    # Very light grey for windows
        }
        
        # Use engine default material as base for greybox look
        try:
            # Load the engine's basic shape material which is perfect for greybox
            basic_material = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
            default_material = unreal.EditorAssetLibrary.load_asset("/Engine/EngineMaterials/DefaultMaterial")
            
            # Use basic shape material if available, otherwise use default
            base_material = basic_material if basic_material else default_material
            
            if base_material:
                # For now, use the same material for all but differentiate by naming
                for material_type in greybox_colors.keys():
                    self.material_library[material_type] = base_material
                
                print("✅ Greybox materials initialized using engine defaults")
            else:
                print("⚠️ Could not load base materials, proceeding without custom materials")
                
        except Exception as e:
            print(f"⚠️ Material initialization failed: {e}")

    def apply_greybox_material(self, actor: unreal.Actor, material_type: str):
        """Apply appropriate greybox material to an actor."""
        if not actor:
            return
            
        static_mesh_component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if static_mesh_component and material_type in self.material_library:
            material = self.material_library[material_type]
            if material:
                try:
                    static_mesh_component.set_material(0, material)
                    print(f"✅ Applied {material_type} greybox material to {actor.get_name()}")
                except Exception as e:
                    print(f"⚠️ Could not apply material {material_type} to {actor.get_name()}: {e}")
        else:
            print(f"⚠️ Material type {material_type} not available for {actor.get_name()}")

    def create_base_scene(self) -> None:
        """Create a base scene with floor, lighting, and basic setup."""
        print("Creating base scene...")
        
        # Clear existing level and create fresh one using modern API
        try:
            # First check if level exists and delete it to avoid material conflicts
            if unreal.EditorAssetLibrary.does_asset_exist(self.level_path):
                print(f"Existing level found at {self.level_path}, removing to start fresh...")
                unreal.EditorAssetLibrary.delete_asset(self.level_path)
            
            # Create new level 
            self.level_editor_subsystem.new_level(self.level_path)
            print(f"Created new level at {self.level_path}")
        except Exception as e:
            print(f"Level creation note: {e}")
            # Continue with current level if creation fails
        
        # Create floor plane - large greybox floor
        floor_actor = self.spawn_static_mesh_actor(
            name="Floor",
            primitive_type="plane",
            location=(0, 0, -5),  # Slightly below ground level
            rotation={'x': 0, 'y': 0, 'z': 0, 'w': 1},
            scale=(50, 50, 1)  # Very large greybox floor for proper scale
        )
        if floor_actor:
            floor_actor.set_actor_label("Greybox_Floor")
            
            # Apply greybox floor material
            self.apply_greybox_material(floor_actor, 'floor')
            
            # Enhanced floor setup for greybox visibility
            try:
                static_mesh_component = floor_actor.get_component_by_class(unreal.StaticMeshComponent)
                if static_mesh_component:
                    print("Floor mesh component found - configuring for greybox appearance")
                    # Enable shadow reception for better greybox lighting
                    try:
                        static_mesh_component.set_editor_property('cast_shadow', True)
                        static_mesh_component.set_editor_property('receive_decals', False)  # Clean greybox look
                        print("✅ Greybox floor properties configured")
                    except:
                        pass
            except Exception as e:
                print(f"Floor greybox setup warning: {e}")
            print("✅ Greybox floor created with proper material and scale")
        
        # Add THE ONLY directional light for realistic daylight (UE5 supports only one for forward shading)
        light_class = unreal.DirectionalLight
        light_location = unreal.Vector(0, 0, 500)
        # Better sun angle: -60 degrees pitch (more realistic sun position), 135 degrees yaw
        light_rotation = unreal.Rotator(-60, 135, 0)  # Proper sun angle for natural lighting
        
        light_actor = self.editor_subsystem.spawn_actor_from_class(
            light_class, light_location, light_rotation
        )
        if light_actor:
            light_actor.set_actor_label("Main_Sun_Light")
            light_component = light_actor.get_component_by_class(unreal.DirectionalLightComponent)
            if light_component:
                # Set high intensity for primary sun light
                light_component.set_intensity(50.0)  # Primary sun intensity
                light_component.set_light_color(unreal.LinearColor(1.0, 0.98, 0.9, 1.0))  # Warm sunlight
                
                # Essential properties for THE primary directional light
                light_component.set_editor_property('cast_shadows', True)
                light_component.set_editor_property('cast_static_shadows', True)
                light_component.set_editor_property('cast_dynamic_shadows', True)
                light_component.set_editor_property('atmosphere_sun_light', True)  # CRITICAL: Mark as sun
                light_component.set_editor_property('affects_world', True)
                
                # Enhanced UE5 lighting properties
                try:
                    # Volumetric lighting for realistic atmosphere
                    light_component.set_editor_property('cast_volumetric_shadow', True)
                    light_component.set_editor_property('light_source_angle', 1.0)  # Larger sun disk
                    light_component.set_editor_property('light_source_soft_angle', 2.0)
                    
                    # Enable modern UE5 lighting features
                    light_component.set_editor_property('use_temperature', False)  # Use color instead
                    light_component.set_editor_property('force_cached_shadows_for_movable_primitives', False)
                    
                    # Enhanced shadow quality
                    light_component.set_editor_property('shadow_bias', 0.5)
                    
                except AttributeError as e:
                    print(f"Some advanced lighting properties not available: {e}")
                
                print("✅ PRIMARY Sun Light created (ONLY DirectionalLight for forward shading)")
        
        # Add secondary fill light for shadow areas (using PointLight instead of DirectionalLight)
        fill_light_class = unreal.PointLight
        fill_light_actor = self.editor_subsystem.spawn_actor_from_class(
            fill_light_class, unreal.Vector(200, 200, 400), unreal.Rotator(0, 0, 0)
        )
        if fill_light_actor:
            fill_light_actor.set_actor_label("Fill_Light")
            fill_component = fill_light_actor.get_component_by_class(unreal.PointLightComponent)
            if fill_component:
                fill_component.set_intensity(15.0)  # Secondary lighting
                fill_component.set_light_color(unreal.LinearColor(0.9, 0.95, 1.0, 1.0))  # Cooler fill light
                fill_component.set_editor_property('cast_shadows', False)  # No shadows for fill
                fill_component.set_editor_property('attenuation_radius', 2000.0)  # Large coverage
                print("Fill light created for shadow areas (PointLight)")
        
        # Add sky light for ambient lighting with enhanced intensity
        sky_light_class = unreal.SkyLight
        sky_light_actor = self.editor_subsystem.spawn_actor_from_class(
            sky_light_class, unreal.Vector(0, 0, 400)
        )
        if sky_light_actor:
            sky_light_actor.set_actor_label("Sky_Light")
            # Set enhanced intensity for sky light to make materials more visible
            sky_component = sky_light_actor.get_component_by_class(unreal.SkyLightComponent)
            if sky_component:
                sky_component.set_intensity(15.0)  # Very high intensity for maximum brightness
                sky_component.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))  # Pure white for maximum lighting
                # Force real-time capture for dynamic lighting
                try:
                    sky_component.set_source_type(unreal.SkyLightSourceType.SLS_CAPTURED_SCENE)
                    sky_component.set_editor_property('real_time_capture', True)
                    sky_component.set_editor_property('cast_shadows', True)
                except AttributeError:
                    # Alternative method if set_source_type doesn't exist
                    try:
                        sky_component.source_type = unreal.SkyLightSourceType.SLS_CAPTURED_SCENE
                        sky_component.real_time_capture = True
                    except:
                        print("Could not set advanced sky light properties - using basic settings")
            print("Sky light created with maximum brightness intensity")
        
        # Add Sky Atmosphere for realistic sky environment that works with main sun light
        try:
            sky_atmosphere_class = unreal.SkyAtmosphere
            sky_atmosphere_actor = self.editor_subsystem.spawn_actor_from_class(
                sky_atmosphere_class, unreal.Vector(0, 0, 0)
            )
            if sky_atmosphere_actor:
                sky_atmosphere_actor.set_actor_label("Sky_Atmosphere")
                # Configure sky atmosphere for enhanced material visibility and sun light compatibility
                atmosphere_component = sky_atmosphere_actor.get_component_by_class(unreal.SkyAtmosphereComponent)
                if atmosphere_component:
                    # Enhanced atmosphere parameters for better lighting and sun compatibility
                    atmosphere_component.set_editor_property('rayleigh_scattering_scale', 2.0)  # Brighter atmosphere
                    atmosphere_component.set_editor_property('mie_scattering_scale', 1.5)
                    atmosphere_component.set_editor_property('ground_albedo', unreal.Color(240, 240, 240))  # Very bright ground reflection
                    
                    # Sun disk enhancements for better main light integration
                    atmosphere_component.set_editor_property('sun_disk_color_scale', 3.0)  # Much brighter sun disk
                    atmosphere_component.set_editor_property('sun_disk_size_scale', 1.5)  # Larger sun disk
                    
                    # Atmosphere transmission for better light penetration
                    try:
                        atmosphere_component.set_editor_property('atmosphere_height', 60.0)  # Lower atmosphere for more direct lighting
                        atmosphere_component.set_editor_property('multi_scattering_factor', 1.5)  # Enhanced scattering
                    except AttributeError:
                        pass
                        
                print("✅ Enhanced Sky Atmosphere created for optimal sun light integration")
        except Exception as e:
            print(f"Sky atmosphere creation note: {e}")
        
        # Add Volumetric Clouds for enhanced sky
        try:
            volumetric_cloud_class = unreal.VolumetricCloud
            volumetric_cloud_actor = self.editor_subsystem.spawn_actor_from_class(
                volumetric_cloud_class, unreal.Vector(0, 0, 1000)
            )
            if volumetric_cloud_actor:
                volumetric_cloud_actor.set_actor_label("Volumetric_Clouds")
                # Configure volumetric clouds
                cloud_component = volumetric_cloud_actor.get_component_by_class(unreal.VolumetricCloudComponent)
                if cloud_component:
                    cloud_component.set_editor_property('layer_bottom_altitude', 5.0)
                    cloud_component.set_editor_property('layer_height', 10.0)
                    cloud_component.set_editor_property('coverage', 0.3)  # Light cloud coverage
                print("Volumetric clouds created for enhanced sky")
        except Exception as e:
            print(f"Volumetric clouds creation note: {e}")
        
        # Add additional point lights for guaranteed scene illumination
        try:
            point_light_class = unreal.PointLight
            # Central overhead light
            center_light = self.editor_subsystem.spawn_actor_from_class(
                point_light_class, unreal.Vector(0, 0, 300)
            )
            if center_light:
                center_light.set_actor_label("Center_Point_Light")
                center_component = center_light.get_component_by_class(unreal.PointLightComponent)
                if center_component:
                    center_component.set_intensity(5000.0)  # Very bright point light
                    center_component.set_light_color(unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
                    center_component.set_editor_property('attenuation_radius', 2000.0)  # Large radius
                    center_component.set_editor_property('cast_shadows', False)  # No shadows for fill lighting
                print("Center point light created for guaranteed illumination")
            
            # Corner lights for even coverage
            corners = [
                (500, 500, 200), (-500, 500, 200), (500, -500, 200), (-500, -500, 200)
            ]
            for i, (x, y, z) in enumerate(corners):
                corner_light = self.editor_subsystem.spawn_actor_from_class(
                    point_light_class, unreal.Vector(x, y, z)
                )
                if corner_light:
                    corner_light.set_actor_label(f"Corner_Light_{i+1}")
                    corner_component = corner_light.get_component_by_class(unreal.PointLightComponent)
                    if corner_component:
                        corner_component.set_intensity(3000.0)  # Bright corner lights
                        corner_component.set_light_color(unreal.LinearColor(1.0, 0.98, 0.95, 1.0))
                        corner_component.set_editor_property('attenuation_radius', 1500.0)
                        corner_component.set_editor_property('cast_shadows', False)
            print("Corner point lights created for even scene coverage")
        except Exception as e:
            print(f"Point lights creation note: {e}")
            
    def spawn_static_mesh_actor(self, name, primitive_type, location, rotation, scale):
        """Spawn a static mesh actor with basic primitive geometry."""
        try:
            # Convert rotation from quaternion dict to Rotator
            if isinstance(rotation, dict):
                # Convert quaternion to euler angles (rough approximation)
                # For a proper conversion, we'd need proper quaternion math
                rotator = unreal.Rotator(
                    roll=rotation.get('x', 0) * 180 / 3.14159,   # Convert radians to degrees
                    pitch=rotation.get('y', 0) * 180 / 3.14159,
                    yaw=rotation.get('z', 0) * 180 / 3.14159
                )
            else:
                rotator = unreal.Rotator(0, 0, 0)
            
            # Convert location and scale to UE5 vectors
            location_vector = unreal.Vector(location[0], location[1], location[2])
            scale_vector = unreal.Vector(scale[0], scale[1], scale[2])
            
            # Create transform
            transform = unreal.Transform(
                location=location_vector,
                rotation=rotator,
                scale=scale_vector
            )
            
            # Spawn the actor
            actor = self.editor_subsystem.spawn_actor_from_class(
                unreal.StaticMeshActor,
                location_vector,
                rotator
            )
            
            if actor:
                # Set the transform
                actor.set_actor_transform(transform, False, False)
                
                # Try to get a basic cube mesh for primitives
                static_mesh_component = actor.get_component_by_class(unreal.StaticMeshComponent)
                if static_mesh_component:
                    # Try multiple paths for basic meshes
                    mesh_paths = [
                        "/Engine/BasicShapes/Cube",
                        "/Engine/Content/BasicShapes/Cube",
                        "/Game/BasicShapes/Cube"
                    ]
                    
                    mesh_loaded = False
                    for mesh_path in mesh_paths:
                        try:
                            if hasattr(unreal, 'EditorAssetLibrary'):
                                cube_mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
                                if cube_mesh:
                                    static_mesh_component.set_static_mesh(cube_mesh)
                                    mesh_loaded = True
                                    print(f"✅ Loaded mesh from {mesh_path}")
                                    break
                        except Exception as e:
                            continue
                    
                    if not mesh_loaded:
                        print(f"⚠️ Could not load mesh for {name}, using default")
                    
                    # Basic greybox mesh setup - materials will be applied separately
                    try:
                        # Configure basic properties for greybox geometry
                        static_mesh_component.set_editor_property('cast_shadow', True)
                        print(f"✅ Configured greybox mesh properties for {name}")
                        
                    except Exception as e:
                        print(f"⚠️ Could not configure mesh properties: {e}")
                        pass
                        
                        print(f"✅ Enhanced material visibility for {name}")
                    except Exception as e:
                        print(f"⚠️ Could not apply enhanced material setup: {e}")
                
                # Set a friendly name
                actor.set_actor_label(f"{name}_{primitive_type}")
                print(f"✅ Created {primitive_type}: {name}")
                return actor
            else:
                print(f"❌ Failed to spawn actor for {name}")
                return None
                
        except Exception as e:
            print(f"Error spawning static mesh actor: {e}")
            return None
    
    def create_room_geometry(self, room_data: Dict[str, Any]) -> List[unreal.Actor]:
        """
        Create room geometry (walls, floor, ceiling).
        
        Args:
            room_data: Room data from scene graph
            
        Returns:
            List of created actors
        """
        actors = []
        
        # Convert cm to UE units (1 UE unit = 1 cm)
        width = room_data['dimensions']['width']
        length = room_data['dimensions']['length'] 
        height = room_data['dimensions']['height']
        
        pos_x = room_data['position']['x']
        pos_y = room_data['position']['y']
        pos_z = room_data['position']['z']
        
        room_name = room_data['name']
        
        # Create walls
        wall_thickness = 10  # 10cm thick walls
        
        # North wall (front)
        north_wall = self.spawn_static_mesh_actor(
            name=f"{room_name}_North_Wall",
            primitive_type="cube",
            location=(pos_x, pos_y + length/2, pos_z + height/2),
            rotation={'x': 0, 'y': 0, 'z': 0, 'w': 1},
            scale=(width/100, wall_thickness/100, height/100)
        )
        if north_wall:
            north_wall.set_actor_label(f"Greybox_{room_name}_North_Wall")
            self.apply_greybox_material(north_wall, 'wall')
            actors.append(north_wall)

        # South wall (back)
        south_wall = self.spawn_static_mesh_actor(
            name=f"{room_name}_South_Wall",
            primitive_type="cube",
            location=(pos_x, pos_y - length/2, pos_z + height/2),
            rotation={'x': 0, 'y': 0, 'z': 0, 'w': 1},
            scale=(width/100, wall_thickness/100, height/100)
        )
        if south_wall:
            south_wall.set_actor_label(f"Greybox_{room_name}_South_Wall")
            self.apply_greybox_material(south_wall, 'wall')
            actors.append(south_wall)

        # East wall (right)
        east_wall = self.spawn_static_mesh_actor(
            name=f"{room_name}_East_Wall",
            primitive_type="cube",
            location=(pos_x + width/2, pos_y, pos_z + height/2),
            rotation={'x': 0, 'y': 0, 'z': 0, 'w': 1},
            scale=(wall_thickness/100, length/100, height/100)
        )
        if east_wall:
            east_wall.set_actor_label(f"Greybox_{room_name}_East_Wall")
            self.apply_greybox_material(east_wall, 'wall')
            actors.append(east_wall)

        # West wall (left) 
        west_wall = self.spawn_static_mesh_actor(
            name=f"{room_name}_West_Wall",
            primitive_type="cube",
            location=(pos_x - width/2, pos_y, pos_z + height/2),
            rotation={'x': 0, 'y': 0, 'z': 0, 'w': 1},
            scale=(wall_thickness/100, length/100, height/100)
        )
        if west_wall:
            west_wall.set_actor_label(f"Greybox_{room_name}_West_Wall")
            self.apply_greybox_material(west_wall, 'wall')
            actors.append(west_wall)

        # Ceiling
        ceiling = self.spawn_static_mesh_actor(
            name=f"{room_name}_Ceiling",
            primitive_type="plane",
            location=(pos_x, pos_y, pos_z + height),
            rotation={'x': 0, 'y': 0, 'z': 0, 'w': 1},
            scale=(width/100, length/100, 1)
        )
        if ceiling:
            ceiling.set_actor_label(f"Greybox_{room_name}_Ceiling")
            self.apply_greybox_material(ceiling, 'ceiling')
            actors.append(ceiling)

        return actors
    
    def create_object(self, object_data: Dict[str, Any]) -> unreal.Actor:
        """
        Create a placeholder object from object data.
        
        Args:
            object_data: Object data from scene graph
            
        Returns:
            Created actor or None if failed
        """
        # Use cube as greybox placeholder for all objects
        width = object_data['dimensions']['width']
        length = object_data['dimensions']['length']
        height = object_data['dimensions']['height']
        
        pos_x = object_data['position']['x']
        pos_y = object_data['position']['y']
        pos_z = object_data['position']['z']
        
        actor = self.spawn_static_mesh_actor(
            name=f"{object_data['name']}_{object_data['type']}",
            primitive_type="cube",
            location=(pos_x, pos_y, pos_z + height/2),  # Place on floor
            rotation=object_data.get('rotation', {'x': 0, 'y': 0, 'z': 0, 'w': 1}),
            scale=(width/100, length/100, height/100)
        )
        
        if actor:
            actor.set_actor_label(f"Greybox_{object_data['name']}_{object_data['type']}")
            
            # Apply greybox material based on object type
            material_type = 'object'  # Default greybox material
            if 'door' in object_data['type'].lower():
                material_type = 'door'
            elif 'window' in object_data['type'].lower():
                material_type = 'window'
            
            self.apply_greybox_material(actor, material_type)
            
            # Remove accent lighting for cleaner greybox aesthetic
            # In greybox scenes, we rely on primary lighting only for clarity
            print(f"✅ Created greybox object: {object_data['name']} ({object_data['type']})")
            
        return actor
    
    def create_special_feature(self, feature_data: Dict[str, Any], room_actors: Dict[str, List[unreal.Actor]]) -> unreal.Actor:
        """
        Create special features like skylights, windows, etc.
        
        Args:
            feature_data: Feature data from scene graph
            room_actors: Dictionary mapping room IDs to their actors
            
        Returns:
            Created actor or None if failed
        """
        if feature_data['type'] == 'skylight':
            # Create a greybox skylight opening (represented as a plane)
            width = feature_data['dimensions']['width']
            length = feature_data['dimensions']['length']
            
            pos_x = feature_data['position']['x']
            pos_y = feature_data['position']['y']
            pos_z = feature_data['position']['z']
            
            skylight = self.spawn_static_mesh_actor(
                name=f"Skylight_{feature_data['id']}",
                primitive_type="plane",
                location=(pos_x, pos_y, pos_z),
                rotation={'x': 0, 'y': 0, 'z': 0, 'w': 1},
                scale=(width/100, length/100, 0.1)
            )
            
            if skylight:
                skylight.set_actor_label(f"Greybox_Skylight_{feature_data['id']}")
                # Apply window material for skylight transparency effect
                self.apply_greybox_material(skylight, 'window')
                print(f"✅ Created greybox skylight: {feature_data['id']}")
                
            return skylight
            
        return None
    
    def attach_object_to_parent(self, child_actor: unreal.Actor, parent_actor: unreal.Actor, anchor: str) -> None:
        """
        Attach a child object to a parent object.
        
        Args:
            child_actor: The child actor to attach
            parent_actor: The parent actor to attach to
            anchor: Anchor point for attachment
        """
        try:
            if anchor == "parent_top":
                # Attach to the top of the parent
                parent_component = parent_actor.get_component_by_class(unreal.StaticMeshComponent)
                child_actor.attach_to_component(
                    parent_component,
                    unreal.AttachmentRule.SNAP_TO_TARGET,
                    unreal.AttachmentRule.SNAP_TO_TARGET,
                    unreal.AttachmentRule.KEEP_WORLD,
                    False
                )
                print(f"Attached {child_actor.get_actor_label()} to top of {parent_actor.get_actor_label()}")
                
        except Exception as e:
            print(f"Failed to attach actors: {e}")
    
    def build_scene_from_json(self, scene_json_path: str) -> None:
        """
        Build the complete scene from JSON data.
        
        Args:
            scene_json_path: Path to the scene JSON file
        """
        try:
            with open(scene_json_path, 'r') as f:
                scene_data = json.load(f)
                
            print(f"Building scene from {scene_json_path}")
            
            # Create base scene first
            self.create_base_scene()
            
            # Track created actors
            room_actors = {}
            object_actors = {}
            
            # Create rooms
            for room_data in scene_data.get('rooms', []):
                print(f"Creating room: {room_data['name']}")
                actors = self.create_room_geometry(room_data)
                room_actors[room_data['id']] = actors
            
            # Create objects
            for object_data in scene_data.get('objects', []):
                print(f"Creating object: {object_data['name']}")
                actor = self.create_object(object_data)
                if actor:
                    object_actors[object_data['id']] = actor
            
            # Handle parent-child relationships
            for object_data in scene_data.get('objects', []):
                if object_data.get('parent_id'):
                    child_actor = object_actors.get(object_data['id'])
                    parent_actor = object_actors.get(object_data['parent_id'])
                    
                    if child_actor and parent_actor:
                        self.attach_object_to_parent(
                            child_actor, parent_actor, object_data.get('anchor', 'parent_top')
                        )
            
            # Create special features
            for feature_data in scene_data.get('special_features', []):
                print(f"Creating feature: {feature_data['type']}")
                self.create_special_feature(feature_data, room_actors)
            
            # Save the level using proper UE5 API
            world = unreal.EditorLevelLibrary.get_editor_world()
            if world:
                # Save the current level
                success = unreal.EditorAssetLibrary.save_asset(self.level_path)
                if success:
                    print(f"Scene saved successfully to {self.level_path}")
                else:
                    print(f"Failed to save scene to {self.level_path}")
            else:
                print("Could not get editor world for saving")
                
        except Exception as e:
            print(f"Failed to build scene: {e}")
            raise


def main():
    """Main entry point for the headless UE5 scene builder."""
    print(f"Script arguments: {sys.argv}")
    print(f"Number of arguments: {len(sys.argv)}")
    
    # Try to get scene JSON path from command line arguments
    scene_json_path = None
    if len(sys.argv) >= 2:
        scene_json_path = sys.argv[1]
    else:
        # For testing/fallback, try the default scene.json in project root
        import os
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)
        fallback_path = os.path.join(project_root, "scene.json")
        if os.path.exists(fallback_path):
            print(f"No command line argument provided, using fallback: {fallback_path}")
            scene_json_path = fallback_path
        else:
            print("Usage: python BuildScene.py <scene_json_path>")
            print("No scene JSON file found in project root either.")
            sys.exit(1)
    
    if not os.path.exists(scene_json_path):
        print(f"Scene JSON file not found: {scene_json_path}")
        sys.exit(1)
    
    try:
        print(f"Building scene from: {scene_json_path}")
        builder = UE5SceneBuilder()
        builder.build_scene_from_json(scene_json_path)
        print("Scene building completed successfully!")
        
    except Exception as e:
        print(f"Scene building failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

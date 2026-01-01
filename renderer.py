"""
Manim rendering service.
Handles code execution and video output.
"""
import os
import tempfile
import subprocess
import shutil
from typing import Optional, Tuple
from pathlib import Path


class ManimRenderer:
    """Handles Manim code rendering to video."""
    
    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = output_dir or tempfile.mkdtemp(prefix="manim_")
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
    
    def render(
        self,
        code: str,
        scene_name: str = "GeneratedScene",
        quality: str = "1920,1080",
        output_filename: Optional[str] = None
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Render Manim code to video.
        
        Args:
            code: Complete Manim Python code
            scene_name: Name of the scene class to render
            quality: Resolution in format "width,height"
            output_filename: Optional custom output filename
        
        Returns:
            Tuple of (success, video_path, error_message)
        """
        # Create temporary directory for this render
        temp_dir = tempfile.mkdtemp(prefix="manim_render_")
        
        try:
            # Write code to file
            code_file = os.path.join(temp_dir, "animation.py")
            with open(code_file, "w", encoding="utf-8") as f:
                f.write(code)
            
            # Build manim command
            cmd = [
                "manim",
                code_file,
                scene_name,
                "-r", quality,
                "--media_dir", temp_dir,
                "-v", "WARNING"
            ]
            
            # Run manim
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode != 0:
                error_msg = result.stderr or result.stdout or "Unknown error"
                return False, None, f"Manim render failed: {error_msg}"
            
            # Find output video
            video_path = self._find_video(temp_dir, scene_name)
            if not video_path:
                return False, None, "Video file not found after render"
            
            # Copy to output directory
            final_filename = output_filename or f"{scene_name}.mp4"
            final_path = os.path.join(self.output_dir, final_filename)
            shutil.copy2(video_path, final_path)
            
            return True, final_path, None
            
        except subprocess.TimeoutExpired:
            return False, None, "Render timeout exceeded (5 minutes)"
        except Exception as e:
            return False, None, f"Render error: {str(e)}"
        finally:
            # Cleanup temp directory
            try:
                shutil.rmtree(temp_dir)
            except:
                pass
    
    def _find_video(self, base_dir: str, scene_name: str) -> Optional[str]:
        """Find the rendered video file."""
        # Manim outputs to media/videos/{filename}/{quality}/{scene_name}.mp4
        for root, dirs, files in os.walk(base_dir):
            for file in files:
                if file.endswith(".mp4") and scene_name in file:
                    return os.path.join(root, file)
        return None


# Global renderer instance
renderer = ManimRenderer()


async def render_manim_code(
    code: str,
    scene_name: str = "GeneratedScene",
    quality: str = "1920,1080"
) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Async wrapper for rendering Manim code.
    
    Returns:
        Tuple of (success, video_path, error_message)
    """
    return renderer.render(code, scene_name, quality)

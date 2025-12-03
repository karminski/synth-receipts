"""
Unit tests for the ImageSaver component.
"""

import pytest
from pathlib import Path
import tempfile
import shutil
from image_saver import ImageSaver


class TestImageSaver:
    """Test suite for ImageSaver component."""
    
    @pytest.fixture
    def temp_output_dir(self):
        """Create a temporary directory for testing."""
        temp_dir = Path(tempfile.mkdtemp())
        yield temp_dir
        # Cleanup after test
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def image_saver(self, temp_output_dir):
        """Create an ImageSaver instance with temporary directory."""
        return ImageSaver(temp_output_dir)
    
    @pytest.fixture
    def sample_image_data(self):
        """Create sample image data for testing."""
        # Simple PNG header + minimal data
        return b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde'
    
    def test_ensure_output_dir_creates_directory(self, image_saver, temp_output_dir):
        """Test that ensure_output_dir creates the directory."""
        # Remove the directory first
        if temp_output_dir.exists():
            shutil.rmtree(temp_output_dir)
        
        assert not temp_output_dir.exists()
        
        image_saver.ensure_output_dir()
        
        assert temp_output_dir.exists()
        assert temp_output_dir.is_dir()
    
    def test_ensure_output_dir_idempotent(self, image_saver, temp_output_dir):
        """Test that ensure_output_dir can be called multiple times safely."""
        image_saver.ensure_output_dir()
        assert temp_output_dir.exists()
        
        # Call again - should not raise error
        image_saver.ensure_output_dir()
        assert temp_output_dir.exists()
    
    def test_save_creates_file_with_correct_name(self, image_saver, temp_output_dir, sample_image_data):
        """Test that save creates a file with the correct naming format."""
        image_saver.ensure_output_dir()
        
        order_id = "0001"
        result_path = image_saver.save(sample_image_data, order_id)
        
        expected_path = temp_output_dir / "0001.png"
        assert result_path == expected_path
        assert result_path.exists()
        assert result_path.name == "0001.png"
    
    def test_save_writes_correct_data(self, image_saver, temp_output_dir, sample_image_data):
        """Test that save writes the correct image data."""
        image_saver.ensure_output_dir()
        
        order_id = "0042"
        result_path = image_saver.save(sample_image_data, order_id)
        
        # Read back the data and verify
        saved_data = result_path.read_bytes()
        assert saved_data == sample_image_data
    
    def test_save_overwrites_existing_file(self, image_saver, temp_output_dir, sample_image_data):
        """Test that save overwrites existing files."""
        image_saver.ensure_output_dir()
        
        order_id = "0010"
        
        # Save first time
        first_data = b"first data"
        image_saver.save(first_data, order_id)
        
        # Save again with different data
        second_data = sample_image_data
        result_path = image_saver.save(second_data, order_id)
        
        # Verify the file contains the second data
        saved_data = result_path.read_bytes()
        assert saved_data == second_data
        assert saved_data != first_data
    
    def test_save_raises_error_for_empty_data(self, image_saver, temp_output_dir):
        """Test that save raises ValueError for empty image data."""
        image_saver.ensure_output_dir()
        
        with pytest.raises(ValueError, match="Cannot save empty image data"):
            image_saver.save(b"", "0001")
    
    def test_save_raises_error_for_empty_order_id(self, image_saver, temp_output_dir, sample_image_data):
        """Test that save raises ValueError for empty order ID."""
        image_saver.ensure_output_dir()
        
        with pytest.raises(ValueError, match="Order ID cannot be empty"):
            image_saver.save(sample_image_data, "")
    
    def test_save_verifies_file_exists(self, image_saver, temp_output_dir, sample_image_data):
        """Test that save verifies the file was created."""
        image_saver.ensure_output_dir()
        
        order_id = "0099"
        result_path = image_saver.save(sample_image_data, order_id)
        
        # File should exist after save
        assert result_path.exists()
        assert result_path.stat().st_size > 0
    
    def test_save_handles_different_order_ids(self, image_saver, temp_output_dir, sample_image_data):
        """Test that save handles various order ID formats."""
        image_saver.ensure_output_dir()
        
        order_ids = ["0001", "0050", "0100"]
        
        for order_id in order_ids:
            result_path = image_saver.save(sample_image_data, order_id)
            assert result_path.exists()
            assert result_path.name == f"{order_id}.png"


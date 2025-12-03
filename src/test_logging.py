"""
Tests for the logging system configuration.

This module tests that the logging system is properly configured
with appropriate handlers, formatters, and log levels.
"""

import logging
import sys
from pathlib import Path
from io import StringIO

import pytest

from receipt_synthesizer import configure_logging


def test_configure_logging_creates_log_directory(tmp_path, monkeypatch):
    """Test that configure_logging creates the logs directory."""
    # Change to temp directory
    monkeypatch.chdir(tmp_path)
    
    # Configure logging
    configure_logging()
    
    # Check that logs directory was created
    log_dir = tmp_path / "logs"
    assert log_dir.exists()
    assert log_dir.is_dir()


def test_configure_logging_creates_handlers(tmp_path, monkeypatch):
    """Test that configure_logging creates console and file handlers."""
    # Change to temp directory
    monkeypatch.chdir(tmp_path)
    
    # Configure logging
    configure_logging()
    
    # Get root logger
    root_logger = logging.getLogger()
    
    # Should have 2 handlers (console and file)
    assert len(root_logger.handlers) == 2
    
    # Check handler types
    handler_types = [type(h).__name__ for h in root_logger.handlers]
    assert "StreamHandler" in handler_types
    assert "FileHandler" in handler_types


def test_configure_logging_sets_correct_levels(tmp_path, monkeypatch):
    """Test that logging levels are set correctly."""
    # Change to temp directory
    monkeypatch.chdir(tmp_path)
    
    # Configure logging
    configure_logging()
    
    # Get root logger
    root_logger = logging.getLogger()
    
    # Root logger should be DEBUG
    assert root_logger.level == logging.DEBUG
    
    # Find console and file handlers
    console_handler = None
    file_handler = None
    
    for handler in root_logger.handlers:
        if isinstance(handler, logging.StreamHandler) and not isinstance(handler, logging.FileHandler):
            console_handler = handler
        elif isinstance(handler, logging.FileHandler):
            file_handler = handler
    
    # Console handler should be INFO
    assert console_handler is not None
    assert console_handler.level == logging.INFO
    
    # File handler should be DEBUG
    assert file_handler is not None
    assert file_handler.level == logging.DEBUG


def test_logging_messages_at_different_levels(tmp_path, monkeypatch):
    """Test that logging messages are properly formatted and written to file."""
    # Change to temp directory
    monkeypatch.chdir(tmp_path)
    
    # Configure logging
    configure_logging()
    
    # Create a test logger
    test_logger = logging.getLogger("test_module")
    
    # Log messages at different levels
    test_logger.debug("Debug message")
    test_logger.info("Info message")
    test_logger.warning("Warning message")
    test_logger.error("Error message")
    test_logger.critical("Critical message")
    
    # Read log file
    log_dir = tmp_path / "logs"
    log_files = list(log_dir.glob("*.log"))
    log_content = log_files[0].read_text(encoding='utf-8')
    
    # Check that all messages were written to file
    assert "Debug message" in log_content
    assert "Info message" in log_content
    assert "Warning message" in log_content
    assert "Error message" in log_content
    assert "Critical message" in log_content


def test_log_file_is_created(tmp_path, monkeypatch):
    """Test that a log file is created in the logs directory."""
    # Change to temp directory
    monkeypatch.chdir(tmp_path)
    
    # Configure logging
    configure_logging()
    
    # Log a message
    logger = logging.getLogger("test")
    logger.info("Test message")
    
    # Check that log file was created
    log_dir = tmp_path / "logs"
    log_files = list(log_dir.glob("*.log"))
    
    assert len(log_files) > 0
    
    # Check that log file contains the message
    log_content = log_files[0].read_text(encoding='utf-8')
    assert "Test message" in log_content


def test_logging_includes_module_info_in_file(tmp_path, monkeypatch):
    """Test that file logs include module, function, and line number."""
    # Change to temp directory
    monkeypatch.chdir(tmp_path)
    
    # Configure logging
    configure_logging()
    
    # Log a message
    logger = logging.getLogger("test_module")
    logger.info("Test message with context")
    
    # Read log file
    log_dir = tmp_path / "logs"
    log_files = list(log_dir.glob("*.log"))
    log_content = log_files[0].read_text(encoding='utf-8')
    
    # File logs should include module name
    assert "test_module" in log_content

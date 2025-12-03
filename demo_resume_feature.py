"""
Demo script to showcase the resume functionality.

This script demonstrates how the resume feature works by:
1. Creating a test environment with some existing images
2. Running the synthesizer to show it skips existing images
3. Running with --overwrite to show it regenerates all images
"""

from pathlib import Path
import shutil

def setup_demo_environment():
    """Create a demo environment with some existing images."""
    print("Setting up demo environment...")
    
    # Create directories
    demo_dir = Path("demo_resume")
    source_dir = demo_dir / "source"
    output_dir = demo_dir / "output"
    
    # Clean up if exists
    if demo_dir.exists():
        shutil.rmtree(demo_dir)
    
    source_dir.mkdir(parents=True)
    output_dir.mkdir(parents=True)
    
    # Create 5 fake source images
    for i in range(1, 6):
        (source_dir / f"img{i}.png").write_text(f"fake image {i}")
    
    # Create 2 existing output images (simulating previous run)
    (output_dir / "0001.png").write_text("existing image 1")
    (output_dir / "0002.png").write_text("existing image 2")
    
    print(f"✓ Created demo environment at: {demo_dir}")
    print(f"  - Source images: {list(source_dir.glob('*.png'))}")
    print(f"  - Existing output images: {list(output_dir.glob('*.png'))}")
    print()
    
    return demo_dir, source_dir, output_dir


def demo_check_existing():
    """Demonstrate the _check_existing_images method."""
    import sys
    sys.path.insert(0, 'src')
    from receipt_synthesizer import ReceiptSynthesizer
    from models import Config
    
    demo_dir, source_dir, output_dir = setup_demo_environment()
    
    print("=" * 60)
    print("DEMO: Checking for existing images")
    print("=" * 60)
    
    config = Config(
        api_key="demo_key",
        source_dir=source_dir,
        output_dir=output_dir,
        overwrite=False
    )
    
    synthesizer = ReceiptSynthesizer(config)
    existing = synthesizer._check_existing_images()
    
    print(f"Found existing images: {existing}")
    print(f"Number of existing images: {len(existing)}")
    print()
    
    print("Expected behavior:")
    print("  - In resume mode (default): Orders 0001 and 0002 will be skipped")
    print("  - In overwrite mode (--overwrite): All orders will be regenerated")
    print()
    
    # Cleanup
    shutil.rmtree(demo_dir)
    print("✓ Demo environment cleaned up")


def show_usage_examples():
    """Show usage examples for the resume feature."""
    print("=" * 60)
    print("USAGE EXAMPLES")
    print("=" * 60)
    print()
    
    print("1. Normal run (first time):")
    print("   python src/receipt_synthesizer.py")
    print("   → Processes all 100 images")
    print()
    
    print("2. Resume after interruption:")
    print("   # Process was interrupted at order 0045")
    print("   python src/receipt_synthesizer.py")
    print("   → Skips orders 0001-0045 (already exist)")
    print("   → Continues from order 0046")
    print()
    
    print("3. Regenerate all images (overwrite mode):")
    print("   python src/receipt_synthesizer.py --overwrite")
    print("   → Regenerates all 100 images, overwriting existing ones")
    print()
    
    print("4. Resume with custom directories:")
    print("   python src/receipt_synthesizer.py --source my_images --output my_output")
    print("   → Uses custom directories and skips existing images")
    print()


def show_output_examples():
    """Show example output for different scenarios."""
    print("=" * 60)
    print("OUTPUT EXAMPLES")
    print("=" * 60)
    print()
    
    print("Resume mode (default):")
    print("-" * 60)
    print("""
Receipt Image Synthesizer v1.0
==================================================

Scanning images... Found 100 images ✓
Initializing Gemini API... ✓
Resume mode: Found 45 existing images, will skip them

Processing images:
[████████████████████████████████████████] 100/100 (100%) - Order 0100
  ⊙ 0001: Skipped (already exists)
  ⊙ 0002: Skipped (already exists)
  ...
  ⊙ 0045: Skipped (already exists)
  ✓ 0046: Generated successfully
  ✓ 0047: Generated successfully
  ...
    """)
    
    print()
    print("Overwrite mode (--overwrite):")
    print("-" * 60)
    print("""
Receipt Image Synthesizer v1.0
==================================================

Scanning images... Found 100 images ✓
Initializing Gemini API... ✓
Overwrite mode: Will regenerate all existing images

Processing images:
[████████████████████████████████████████] 100/100 (100%) - Order 0100
  ✓ 0001: Generated successfully
  ✓ 0002: Generated successfully
  ...
    """)


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("RECEIPT IMAGE SYNTHESIZER - RESUME FEATURE DEMO")
    print("=" * 60)
    print()
    
    # Run demos
    demo_check_existing()
    print()
    show_usage_examples()
    print()
    show_output_examples()
    
    print("\n" + "=" * 60)
    print("DEMO COMPLETE")
    print("=" * 60)

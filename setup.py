"""
Setup script for Insurance Filing Automation
Run this after cloning the repository
"""
import subprocess
import sys
import shutil
from pathlib import Path


def run_command(cmd, description):
    """Run a shell command"""
    print(f"\n{'='*60}")
    print(f"📋 {description}")
    print(f"{'='*60}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        print("✅ Success")
    else:
        print(f"❌ Error: {result.stderr}")
        return False
    return True


def main():
    """Main setup function"""
    print("\n🚀 Insurance Filing Automation - Setup\n")
    
    # Check Python version
    version = sys.version_info
    print(f"Python version: {version.major}.{version.minor}.{version.micro}")
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        print("❌ Python 3.9 or higher is required")
        sys.exit(1)
    
    # Install Python packages
    if not run_command(
        f"{sys.executable} -m pip install -r requirements.txt",
        "Installing Python dependencies"
    ):
        print("Failed to install dependencies")
        sys.exit(1)
    
    # Install Playwright browsers
    if not run_command(
        f"{sys.executable} -m playwright install chromium",
        "Installing Playwright Chromium browser"
    ):
        print("Warning: Playwright browser installation failed")
    
    # Create .env file if it doesn't exist
    env_file = Path('.env')
    env_example = Path('.env.example')
    
    if not env_file.exists() and env_example.exists():
        shutil.copy(env_example, env_file)
        print("\n✅ Created .env file from template")
        print("📝 Please edit .env with your settings")
    
    # Create necessary directories
    directories = [
        'data/input',
        'data/output',
        'data/output/screenshots',
        'logs'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    print("\n✅ Setup completed successfully!")
    print("\n📚 Next steps:")
    print("   1. Edit .env with your configuration")
    print("   2. Update config/settings.json with your form mappings")
    print("   3. Place your Excel data in data/input/")
    print("   4. Run: python src/main.py")
    print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    main()

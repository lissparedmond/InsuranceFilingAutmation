"""
Demo: Event-Based vs Polling - Browser Load Detection

This script demonstrates the difference between:
1. Blind waiting (polling with sleep)
2. Event-based detection (listening to browser events)
"""

import asyncio
import sys
from pathlib import Path
import time

sys.path.insert(0, str(Path(__file__).parent / 'src'))

from utils.logger import setup_logger
from utils.config_loader import load_env
from automation.browser_manager import BrowserManager


async def demo_blind_waiting():
    """
    OLD WAY: Blind waiting - just guess how long to wait
    """
    print("\n" + "="*60)
    print("DEMO 1: BLIND WAITING (Old Way)")
    print("="*60)
    
    logger = setup_logger()
    env = load_env()
    browser_manager = BrowserManager(env)
    
    try:
        await browser_manager.start()
        
        # Navigate
        print("\n1. Navigating to website...")
        start = time.time()
        await browser_manager.navigate("https://www.example.com")
        
        # Blind wait - just guess!
        print("2. Waiting blindly for 5 seconds...")
        await asyncio.sleep(5)  # ❌ Is this enough? Too much?
        elapsed = time.time() - start
        
        print(f"3. Done! Took {elapsed:.2f} seconds")
        print("   ❌ Problem: We don't know if 5 seconds was enough!")
        print("   ❌ Problem: Might fail if page loads slowly")
        print("   ❌ Problem: Wastes time if page loads quickly")
        
    finally:
        await browser_manager.close()


async def demo_event_based():
    """
    NEW WAY: Event-based detection - listen to browser events
    """
    print("\n" + "="*60)
    print("DEMO 2: EVENT-BASED DETECTION (New Way)")
    print("="*60)
    
    logger = setup_logger()
    env = load_env()
    browser_manager = BrowserManager(env)
    
    try:
        await browser_manager.start()
        
        # Navigate with event waiting
        print("\n1. Navigating to website...")
        start = time.time()
        await browser_manager.navigate("https://www.example.com", wait_until='load')
        
        # Event-based wait
        print("2. Listening to browser load events...")
        
        # Check current state
        state = await browser_manager.check_load_state()
        print(f"   Document ready state: {state['readyState']}")
        
        # Wait for specific events
        print("3. Waiting for load event...")
        await browser_manager.wait_for_load_event('load')
        print("   ✓ 'load' event fired!")
        
        print("4. Waiting for network to be idle...")
        await browser_manager.wait_for_network_settled()
        print("   ✓ Network is idle!")
        
        print("5. Waiting for DOM to stabilize...")
        await browser_manager.wait_for_dom_stable()
        print("   ✓ DOM stable!")
        
        elapsed = time.time() - start
        
        print(f"\n6. Done! Took {elapsed:.2f} seconds")
        print("   ✓ Waited exactly as long as needed")
        print("   ✓ Know for certain page is ready")
        print("   ✓ Reacts to actual browser state")
        
    finally:
        await browser_manager.close()


async def demo_complete_check():
    """
    BEST WAY: Complete event-based check (combines everything)
    """
    print("\n" + "="*60)
    print("DEMO 3: COMPLETE EVENT-BASED CHECK (Best Way)")
    print("="*60)
    
    logger = setup_logger()
    env = load_env()
    browser_manager = BrowserManager(env)
    
    try:
        await browser_manager.start()
        page = await browser_manager.get_page()
        
        # Navigate
        print("\n1. Navigating to website...")
        start = time.time()
        await browser_manager.navigate("https://www.example.com")
        
        # Complete event-based check
        print("2. Running complete event-based load detection...")
        print("   Checking all browser events...")
        
        await browser_manager.wait_for_page_fully_loaded(
            check_dom=True,
            check_resources=True,
            check_network=True
        )
        
        elapsed = time.time() - start
        
        # Verify load state
        state = await browser_manager.check_load_state()
        print(f"\n3. Final state check:")
        print(f"   ✓ Ready state: {state['readyState']}")
        print(f"   ✓ Complete: {state['complete']}")
        print(f"   ✓ Has loading indicators: {state['hasLoadingIndicators']}")
        
        print(f"\n4. Done! Took {elapsed:.2f} seconds")
        print("   ✅ MOST RELIABLE - All events confirmed!")
        
    finally:
        await browser_manager.close()


async def demo_real_world_scenario():
    """
    REAL WORLD: Clicking navigation and waiting for page load
    """
    print("\n" + "="*60)
    print("DEMO 4: REAL WORLD - Navigation Click")
    print("="*60)
    
    logger = setup_logger()
    env = load_env()
    browser_manager = BrowserManager(env)
    
    try:
        await browser_manager.start()
        page = await browser_manager.get_page()
        
        # Navigate to initial page
        print("\n1. Loading initial page...")
        await browser_manager.navigate("https://www.example.com")
        await browser_manager.wait_for_page_fully_loaded()
        print("   ✓ Initial page loaded")
        
        # Simulate clicking a navigation link
        print("\n2. Clicking navigation link (simulated)...")
        # await browser_manager.safe_click('text=About')
        
        print("3. Checking if page is still loading...")
        state = await browser_manager.check_load_state()
        
        if not state['complete']:
            print("   ⏳ Page still loading, waiting for events...")
            await browser_manager.wait_for_page_fully_loaded()
        else:
            print("   ✓ Page already loaded!")
        
        print("\n4. Page is now ready for interaction!")
        print("   ✓ Can safely fill forms")
        print("   ✓ Can safely click buttons")
        print("   ✓ Can safely extract data")
        
    finally:
        await browser_manager.close()


async def demo_check_load_state_real_time():
    """
    DEMO: Real-time load state monitoring
    """
    print("\n" + "="*60)
    print("DEMO 5: REAL-TIME LOAD STATE MONITORING")
    print("="*60)
    
    logger = setup_logger()
    env = load_env()
    browser_manager = BrowserManager(env)
    
    try:
        await browser_manager.start()
        
        print("\n1. Starting navigation...")
        navigation_task = asyncio.create_task(
            browser_manager.navigate("https://www.example.com")
        )
        
        # Monitor state while loading
        print("2. Monitoring load state in real-time:\n")
        
        for i in range(5):
            await asyncio.sleep(0.5)
            state = await browser_manager.check_load_state()
            
            status = "🟢" if state['complete'] else "🟡" if state['interactive'] else "🔴"
            print(f"   {status} [{i*0.5:.1f}s] ReadyState: {state['readyState']:12} | "
                  f"Complete: {state['complete']}")
            
            if state['complete']:
                break
        
        await navigation_task
        
        print("\n3. Final state:")
        final_state = await browser_manager.check_load_state()
        print(f"   ✓ Ready state: {final_state['readyState']}")
        print(f"   ✓ Page is complete: {final_state['complete']}")
        
    finally:
        await browser_manager.close()


def main():
    """Run all demos"""
    print("\n" + "="*60)
    print("EVENT-BASED vs POLLING DEMONSTRATIONS")
    print("="*60)
    print("\nThese demos show the difference between blind waiting")
    print("and event-based detection for browser load completion.")
    
    demos = {
        '1': ('Blind Waiting (Old Way)', demo_blind_waiting),
        '2': ('Event-Based Detection (New Way)', demo_event_based),
        '3': ('Complete Check (Best Way)', demo_complete_check),
        '4': ('Real World Scenario', demo_real_world_scenario),
        '5': ('Real-Time Monitoring', demo_check_load_state_real_time),
        'all': ('Run All Demos', None)
    }
    
    print("\nAvailable Demos:")
    for key, (name, _) in demos.items():
        print(f"  {key}. {name}")
    
    choice = input("\nSelect demo (1-5 or 'all'): ").strip().lower()
    
    if choice == 'all':
        print("\nRunning all demos...\n")
        asyncio.run(demo_blind_waiting())
        asyncio.run(demo_event_based())
        asyncio.run(demo_complete_check())
        asyncio.run(demo_real_world_scenario())
        asyncio.run(demo_check_load_state_real_time())
    elif choice in demos and demos[choice][1]:
        asyncio.run(demos[choice][1]())
    else:
        print("Invalid choice!")
        return
    
    print("\n" + "="*60)
    print("✅ DEMOS COMPLETE")
    print("="*60)
    print("\nKey Takeaways:")
    print("  1. Event-based detection is more reliable than blind waiting")
    print("  2. check_load_state() lets you see current state without waiting")
    print("  3. wait_for_page_fully_loaded() combines all checks for best results")
    print("  4. Browser events tell you EXACTLY when loading is complete")
    print("\nSee EVENT_BASED_LOAD_DETECTION.md for full documentation")


if __name__ == "__main__":
    main()

import sys
import random
import asyncio
from faker import Faker
from playwright.async_api import async_playwright

fake = Faker()

async def fill_form(page, url):
    await page.goto(url)
    
    while True:
        # Wait for form to load
        await page.wait_for_load_state("networkidle")
        await asyncio.sleep(1) # Reduced sleep for speed
        
        # 1. Fill Short Text Inputs
        text_inputs = await page.locator('input[type="text"]:visible').all()
        for t in text_inputs:
            # If the input is empty
            if not await t.input_value():
                await t.fill(fake.word().capitalize())
                
        # 2. Fill Paragraphs (Textareas)
        textareas = await page.locator('textarea:visible').all()
        for ta in textareas:
            if not await ta.input_value():
                await ta.fill(fake.sentence())
                
        # 3. Radio Buttons
        radiogroups = await page.locator('div[role="radiogroup"]:visible').all()
        for rg in radiogroups:
            # check if one is already checked
            radios = await rg.locator('div[role="radio"]').all()
            if radios:
                # pick a random radio
                r = random.choice(radios)
                await r.click()
                await asyncio.sleep(0.05)
                
        # 4. Checkboxes
        checkboxes = await page.locator('div[role="checkbox"]:visible').all()
        for cb in checkboxes:
            if random.random() > 0.5: # 50% chance to click a checkbox
                if await cb.get_attribute("aria-checked") == "false":
                    await cb.click()
                    await asyncio.sleep(0.05)

        # 5. Dropdowns
        dropdowns = await page.locator('div[role="listbox"]:visible').all()
        for dd in dropdowns:
            await dd.click()
            await asyncio.sleep(0.2) # wait for options to appear
            
            options = await page.locator('div[role="option"]:visible').all()
            
            valid_options = []
            for opt in options:
                text = await opt.text_content()
                if text and text.strip() != "Choose":
                    valid_options.append(opt)
            
            if valid_options:
                opt = random.choice(valid_options)
                await opt.click()
                await asyncio.sleep(0.1)

        # 6. Pagination / Submit
        buttons = await page.locator('div[role="button"]:visible').all()
        clicked_advance = False
        
        for btn in buttons:
            text = await btn.text_content()
            if text:
                text = text.strip().lower()
                if text in ["next", "submit"]:
                    await btn.click()
                    clicked_advance = True
                    break
        
        # After clicking next or submit, let's wait a bit
        await asyncio.sleep(2)
        
        # Check if we submitted successfully (look for "Submit another response" link)
        success_link = page.locator('a:has-text("Submit another response")')
        if await success_link.is_visible():
            break
            
        if not clicked_advance:
            break

async def worker(browser, url, num_submissions, worker_id):
    """
    A worker handles a specific number of submissions for a given URL using a single page context.
    """
    context = await browser.new_context()
    page = await context.new_page()
    for i in range(num_submissions):
        print(f"[Worker {worker_id}] Submitting response {i+1}/{num_submissions} for {url} ...")
        try:
            await fill_form(page, url)
            
            # optionally click "Submit another response" to speed up instead of goto(url) again
            another = page.locator('a:has-text("Submit another response")')
            if await another.is_visible() and i < num_submissions - 1:
                await another.click()
            else:
                await page.goto(url)
        except Exception as e:
            print(f"[Worker {worker_id}] Error during submission {i+1} for {url}: {e}")
            
    await context.close()

async def main():
    # You can add multiple Google Form links to this list
    urls = [
  
        'https://forms.gle/zKLMrJyLJmx27pUU6','https://forms.gle/YLDFWUo6JHYw6N1g9',
        'https://forms.gle/CZdyJVSpc2wEze1b8','https://forms.gle/wmqPxVntjfTpRx9t9',
        'https://forms.gle/2b11PfD7miKcQAW87', 'https://forms.gle/Sf3dVSJHNjZR6CKE9',
        'https://forms.gle/9ma1Uy9By8NF2wjp7','https://forms.gle/nXesfEJMAjzsPSmv7',

        
     
    ]
    
    # If URLs are provided via command line, use those instead
    if len(sys.argv) > 1:
        urls = sys.argv[1:]

    # Number of responses to generate for EACH form
    total_responses_per_url = 15
    
    # To speed things up, we distribute the total responses across concurrent workers.
    # E.g. 5 workers doing 10 responses each, running concurrently.
    concurrent_workers_per_url = 5
    
    async with async_playwright() as p:
        # headless=True is much faster. It runs in the background without UI overhead.
        browser = await p.chromium.launch(headless=True)
        
        tasks = []
        worker_id = 1
        
        for url in urls:
            # Distribute responses evenly across workers
            base_responses = total_responses_per_url // concurrent_workers_per_url
            remainder = total_responses_per_url % concurrent_workers_per_url
            
            for w in range(concurrent_workers_per_url):
                worker_responses = base_responses + (1 if w < remainder else 0)
                if worker_responses > 0:
                    tasks.append(worker(browser, url, worker_responses, worker_id))
                    worker_id += 1
        
        print(f"Starting {len(tasks)} concurrent workers to process {len(urls)} links...")
        
        # Run all workers concurrently
        await asyncio.gather(*tasks)
        
        await browser.close()
        print("All forms processed.")

if __name__ == "__main__":
    asyncio.run(main())
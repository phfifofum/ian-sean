#!/usr/bin/env python3
"""
Job Scheduler for Daily News Crawl
Provides cron-like scheduling and job management for automated news crawling
"""
import asyncio
import argparse
import logging
import os
import sys
import json
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
import subprocess
import signal

# Add src to path for imports
script_dir = Path(__file__).parent
src_dir = script_dir.parent / "src"
sys.path.insert(0, str(src_dir))

from daily_crawl import DailyCrawlJob

# Configure logging
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
logger = logging.getLogger(__name__)

@dataclass
class JobSchedule:
    """Job schedule configuration"""
    name: str
    time: time  # Time to run the job
    enabled: bool = True
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    direct_urls: Optional[List[str]] = None

class NewsJobScheduler:
    """Scheduler for automated news crawling jobs"""
    
    def __init__(self, config_file: Path = None):
        self.script_dir = Path(__file__).parent
        self.config_file = config_file or self.script_dir / "job_config.json"
        self.schedules: List[JobSchedule] = []
        self.running = False
        
        # Create logs directory
        self.logs_dir = self.script_dir / "logs"
        self.logs_dir.mkdir(exist_ok=True)
        
        # Set up logging to file
        log_handler = logging.FileHandler(
            self.logs_dir / f"scheduler_{datetime.now().strftime('%Y%m%d')}.log"
        )
        log_handler.setFormatter(logging.Formatter(LOG_FORMAT))
        logger.addHandler(log_handler)
    
    def load_config(self):
        """Load job schedules from config file"""
        try:
            if self.config_file.exists():
                with open(self.config_file) as f:
                    config_data = json.load(f)
                
                self.schedules = []
                for job_data in config_data.get("schedules", []):
                    # Parse time string (HH:MM format)
                    time_parts = job_data["time"].split(":")
                    job_time = time(int(time_parts[0]), int(time_parts[1]))
                    
                    schedule = JobSchedule(
                        name=job_data["name"],
                        time=job_time,
                        enabled=job_data.get("enabled", True),
                        direct_urls=job_data.get("direct_urls", [])
                    )
                    
                    # Parse last_run if present
                    if job_data.get("last_run"):
                        schedule.last_run = datetime.fromisoformat(job_data["last_run"])
                    
                    self.schedules.append(schedule)
                
                logger.info(f"Loaded {len(self.schedules)} job schedules from config")
            else:
                # Create default config
                self.create_default_config()
                
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            self.create_default_config()
    
    def create_default_config(self):
        """Create default job schedules"""
        logger.info("Creating default job schedule configuration")
        
        self.schedules = [
            JobSchedule(
                name="daily_db_update",
                time=time(9, 0),  # 9:00 AM
                enabled=True,
                direct_urls=[]
            )
        ]
        
        self.save_config()
    
    def save_config(self):
        """Save current schedules to config file"""
        try:
            config_data = {
                "schedules": []
            }
            
            for schedule in self.schedules:
                job_data = {
                    "name": schedule.name,
                    "time": schedule.time.strftime("%H:%M"),
                    "enabled": schedule.enabled,
                    "direct_urls": schedule.direct_urls or []
                }
                
                if schedule.last_run:
                    job_data["last_run"] = schedule.last_run.isoformat()
                
                config_data["schedules"].append(job_data)
            
            with open(self.config_file, "w") as f:
                json.dump(config_data, f, indent=2)
            
            logger.info(f"Saved job configuration to {self.config_file}")
            
        except Exception as e:
            logger.error(f"Failed to save config: {e}")
    
    def calculate_next_runs(self):
        """Calculate next run times for all schedules"""
        now = datetime.now()
        
        for schedule in self.schedules:
            if not schedule.enabled:
                schedule.next_run = None
                continue
            
            # Calculate next run time
            today = now.date()
            next_run = datetime.combine(today, schedule.time)
            
            # If the time has already passed today, schedule for tomorrow
            if next_run <= now:
                next_run = datetime.combine(today + timedelta(days=1), schedule.time)
            
            schedule.next_run = next_run
    
    async def run_job(self, schedule: JobSchedule) -> bool:
        """Run a scheduled job"""
        logger.info(f"🚀 Running job: {schedule.name}")
        
        try:
            # Create and run the crawl job
            job = DailyCrawlJob(direct_urls=schedule.direct_urls)
            results = await job.run()
            
            # Update last run time
            schedule.last_run = datetime.now()
            
            # Log results
            logger.info(f"✅ Job {schedule.name} completed successfully")
            logger.info(f"📊 Results: {results['total_articles']} articles processed")
            
            # Save updated config
            self.save_config()
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Job {schedule.name} failed: {e}")
            return False
    
    def get_next_job(self) -> Optional[JobSchedule]:
        """Get the next job that needs to run"""
        now = datetime.now()
        next_job = None
        
        for schedule in self.schedules:
            if not schedule.enabled or not schedule.next_run:
                continue
            
            if schedule.next_run <= now:
                if next_job is None or schedule.next_run < next_job.next_run:
                    next_job = schedule
        
        return next_job
    
    async def run_scheduler(self):
        """Main scheduler loop"""
        logger.info("📅 Starting job scheduler")
        self.running = True
        
        try:
            while self.running:
                # Calculate next run times
                self.calculate_next_runs()
                
                # Check for jobs that need to run
                next_job = self.get_next_job()
                
                if next_job:
                    logger.info(f"⏰ Running scheduled job: {next_job.name}")
                    await self.run_job(next_job)
                    
                    # Recalculate next run time for this job
                    self.calculate_next_runs()
                
                # Show status
                self.show_status()
                
                # Sleep for 1 minute before checking again
                await asyncio.sleep(60)
                
        except asyncio.CancelledError:
            logger.info("📅 Scheduler stopped")
        except Exception as e:
            logger.error(f"❌ Scheduler error: {e}")
        finally:
            self.running = False
    
    def show_status(self):
        """Show current scheduler status"""
        now = datetime.now()
        print(f"\n📅 Scheduler Status ({now.strftime('%Y-%m-%d %H:%M:%S')})")
        print("=" * 60)
        
        for schedule in self.schedules:
            status = "✅" if schedule.enabled else "❌"
            last_run = schedule.last_run.strftime("%Y-%m-%d %H:%M") if schedule.last_run else "Never"
            next_run = schedule.next_run.strftime("%Y-%m-%d %H:%M") if schedule.next_run else "Disabled"
            
            print(f"{status} {schedule.name:<25} | Next: {next_run:<16} | Last: {last_run}")
            
            if schedule.direct_urls:
                print(f"   📎 Direct URLs: {len(schedule.direct_urls)}")
        
        print("=" * 60)
    
    def add_job(self, name: str, time_str: str, direct_urls: List[str] = None):
        """Add a new scheduled job"""
        time_parts = time_str.split(":")
        job_time = time(int(time_parts[0]), int(time_parts[1]))
        
        schedule = JobSchedule(
            name=name,
            time=job_time,
            enabled=True,
            direct_urls=direct_urls or []
        )
        
        self.schedules.append(schedule)
        self.save_config()
        
        logger.info(f"Added job: {name} at {time_str}")
    
    def remove_job(self, name: str):
        """Remove a scheduled job"""
        self.schedules = [s for s in self.schedules if s.name != name]
        self.save_config()
        
        logger.info(f"Removed job: {name}")
    
    def enable_job(self, name: str):
        """Enable a scheduled job"""
        for schedule in self.schedules:
            if schedule.name == name:
                schedule.enabled = True
                self.save_config()
                logger.info(f"Enabled job: {name}")
                return
        
        logger.error(f"Job not found: {name}")
    
    def disable_job(self, name: str):
        """Disable a scheduled job"""
        for schedule in self.schedules:
            if schedule.name == name:
                schedule.enabled = False
                self.save_config()
                logger.info(f"Disabled job: {name}")
                return
        
        logger.error(f"Job not found: {name}")

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info(f"Received signal {signum}, shutting down...")
    sys.exit(0)

async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="News Crawl Job Scheduler")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Run scheduler
    run_parser = subparsers.add_parser("run", help="Run the job scheduler")
    run_parser.add_argument("--config", help="Configuration file path")
    
    # Add job
    add_parser = subparsers.add_parser("add", help="Add a scheduled job")
    add_parser.add_argument("name", help="Job name")
    add_parser.add_argument("time", help="Time to run (HH:MM format)")
    add_parser.add_argument("--urls", nargs="*", help="Direct URLs to crawl")
    
    # Remove job
    remove_parser = subparsers.add_parser("remove", help="Remove a scheduled job")
    remove_parser.add_argument("name", help="Job name to remove")
    
    # Enable/disable job
    enable_parser = subparsers.add_parser("enable", help="Enable a scheduled job")
    enable_parser.add_argument("name", help="Job name to enable")
    
    disable_parser = subparsers.add_parser("disable", help="Disable a scheduled job")
    disable_parser.add_argument("name", help="Job name to disable")
    
    # List jobs
    list_parser = subparsers.add_parser("list", help="List all scheduled jobs")
    
    # Run now
    now_parser = subparsers.add_parser("now", help="Run crawl job immediately")
    now_parser.add_argument("--urls", nargs="*", help="Direct URLs to crawl")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create scheduler
    config_file = Path(args.config) if args.config else None
    scheduler = NewsJobScheduler(config_file)
    scheduler.load_config()
    
    if args.command == "run":
        await scheduler.run_scheduler()
    
    elif args.command == "add":
        scheduler.add_job(args.name, args.time, args.urls)
    
    elif args.command == "remove":
        scheduler.remove_job(args.name)
    
    elif args.command == "enable":
        scheduler.enable_job(args.name)
    
    elif args.command == "disable":
        scheduler.disable_job(args.name)
    
    elif args.command == "list":
        scheduler.show_status()
    
    elif args.command == "now":
        logger.info("Running immediate crawl job...")
        job = DailyCrawlJob(direct_urls=args.urls)
        results = await job.run()
        print(f"\n📊 Immediate crawl completed:")
        print(f"Total articles: {results['total_articles']}")
        print(f"Duration: {results['duration_seconds']:.1f} seconds")

if __name__ == "__main__":
    asyncio.run(main())
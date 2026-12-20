import sys
from crawl import crawl_site_async
import asyncio
from json_report import write_json_report

async def main():
    if len(sys.argv) < 4:
        print("not enough arguments provided")
        sys.exit(1)
    elif len(sys.argv) > 4:
        print("too many arguments provided")
        sys.exit(1)
    else:
        print(f"Starting crawl of: {sys.argv[1]}")
        result = await crawl_site_async(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
        #print(len(result))
        #for item in result.values():
        #    print(item)
    write_json_report(result)


if __name__ == "__main__":
    asyncio.run(main())

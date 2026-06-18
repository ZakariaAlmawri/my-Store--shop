import asyncio
import sys
from sqlalchemy import select, delete
from app.core.database import AsyncSessionLocal
from app.modules.payments.models import PaymentGateway
import app.modules.auth.models
import app.modules.store.models
import app.modules.customers.models
import app.modules.catalog.models
import app.modules.inventory.models
import app.modules.sales.models
import app.modules.marketing.models
import app.modules.settings.models
import app.modules.payments.models
import app.modules.logistics.models

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

async def cleanup_icons():
    async with AsyncSessionLocal() as db:
        print("Cleaning up duplicate payment gateways...")
        
        # Get all gateways
        stmt = select(PaymentGateway)
        result = await db.execute(stmt)
        gateways = result.scalars().all()
        
        # Group by slug
        gateway_map = {}
        for gw in gateways:
            if gw.slug not in gateway_map:
                gateway_map[gw.slug] = []
            gateway_map[gw.slug].append(gw)
            
        for slug, gw_list in gateway_map.items():
            if len(gw_list) > 1:
                print(f"Found duplicates for {slug}: {[g.icon_url for g in gw_list]}")
                # Prefer SVG, delete PNG
                svg_gw = next((g for g in gw_list if '.svg' in g.icon_url), None)
                png_gw = next((g for g in gw_list if '.png' in g.icon_url), None)
                
                if svg_gw and png_gw:
                    print(f"Deleting duplicate PNG gateway for {slug}: {png_gw.id}")
                    await db.delete(png_gw)
                elif not svg_gw:
                   # Only have PNGs, convert one to SVG and delete others? 
                   # Or just update the first one.
                   pass
            elif len(gw_list) == 1:
                gw = gw_list[0]
                if '.png' in gw.icon_url:
                     print(f"Updating single PNG gateway {slug} to SVG")
                     gw.icon_url = gw.icon_url.replace('.png', '.svg')
                     db.add(gw)

        await db.commit()
        print("Cleanup complete!")

if __name__ == "__main__":
    asyncio.run(cleanup_icons())

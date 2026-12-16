from collections import defaultdict
from datetime import timedelta
from pathlib import Path
from markupsafe import Markup

from uber.config import c, Config, dynamic, parse_config, request_cached_property, dynamic
from uber.menu import MenuItem
from uber.utils import localized_now

config = parse_config("magprime", Path(__file__).parents[0])
c.include_plugin_config(config)

@Config.mixin
class ExtraConfig:
    @property
    def SEASON_BADGE_PRICE(self):
        return self.BADGE_PRICE + self.SEASON_LEVEL

    @property
    def SEASON_EVENTS(self):
        return config['season_events']
    
    @property
    def SWADGE_PACK_LEVELS(self):
        """Return the prices of the merch packs that include a Swadge, lowest first."""
        # A bonus_level of 0 is off; without the check, 0 would name the "No thanks" option as a Swadge pack.
        levels = [self.SEASON_LEVEL]
        if self.BONUS_LEVEL and self.BONUS_LEVEL in self.DONATION_TIERS:
            levels.append(self.BONUS_LEVEL)
        return sorted(levels)

    @property
    def SWADGE_PACKS(self):
        """Return the Swadge packs as attendee copy, e.g. "Second Chance and the Hero of Rhyme"."""
        return ' and the '.join(self.DONATION_TIERS[price] for price in self.SWADGE_PACK_LEVELS)

    @property
    def SUPERSTAR_MINIMUM(self):
        return list(c.SUPERSTAR_DONATIONS.keys())[1]
    
    @property
    def EXTRA_ADDON_STATS(self):
        swadge_desc = f"Number of ${self.SWADGE_PRICE} swadge add-ons purchased"
        swadge_count = self.SWADGE_ADDON_COUNT
        if getattr(self, 'SWADGE_ADDON_STOCK', None) is not None:
            swadge_desc += " / available / remaining"
            swadge_count = f"{self.SWADGE_ADDON_COUNT} / {self.SWADGE_ADDON_STOCK} / {int(self.SWADGE_ADDON_STOCK) - self.SWADGE_ADDON_COUNT}"
        if 'swadge_addon' in c.UNAVAILABLE_ITEMS:
            swadge_count += Markup(" <em>(Locked)</em>")

        return [(swadge_desc, swadge_count)]
    
    @request_cached_property
    @dynamic
    def SWADGE_ADDON_COUNT(self):
        from uber.models import Session, Attendee

        with Session() as session:
            count = session.query(Attendee).filter(
                Attendee.swadge_addon == True, Attendee.amount_extra == c.SUPPORTER_LEVEL,
                ~Attendee.badge_status.in_([c.INVALID_GROUP_STATUS, c.INVALID_STATUS,
                                            c.IMPORTED_STATUS, c.REFUNDED_STATUS])
                ).count()
        return count

    @property
    def PREREG_BADGE_TYPES(self):
        types = [self.ATTENDEE_BADGE, self.PSEUDO_DEALER_BADGE]
        if c.AGE_GROUP_CONFIGS[c.UNDER_13]['can_register']:
            types.append(self.PSEUDO_UNDER_13_BADGE)
        for reg_open, badge_type in [(self.BEFORE_GROUP_PREREG_TAKEDOWN, self.PSEUDO_GROUP_BADGE)]:
            if reg_open:
                types.append(badge_type)
        return types

    @property
    def DEALER_REG_OPEN(self):
        return self.AFTER_DEALER_REG_START and self.BEFORE_DEALER_REG_SHUTDOWN and not self.DEALER_REG_SOFT_CLOSED

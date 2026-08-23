"""
CharacterCreateSoftware: XML Data Models & Project Serialization Engine
-----------------------------------------------------------------------
Handles XML project saving, loading, schema validation, and Content Patcher
mod generation using structured XML data.
"""

from __future__ import annotations
import os
import json
import shutil
import zipfile
import xml.etree.ElementTree as ET
from xml.dom import minidom
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from PIL import Image


def prettify_xml(elem: ET.Element) -> str:
    """Return a pretty-printed XML string with clean indentation."""
    rough_string = ET.tostring(elem, encoding="utf-8")
    reparsed = minidom.parseString(rough_string)
    return reparsed.toprettyxml(indent="  ")


@dataclass
class CharacterIdentity:
    internal_name: str = "Galahad"
    display_name: str = "Sir Galahad"
    author: str = "ModAuthor"
    version: str = "1.0.0"
    gender: str = "Male"
    age: str = "Adult"
    manners: str = "Polite"
    social_anxiety: str = "Neutral"
    optimism: str = "Positive"
    can_be_romanced: bool = True
    birthday_season: str = "summer"
    birthday_day: int = 14
    home_location: str = "Town"
    home_x: int = 42
    home_y: int = 75
    home_direction: str = "down"


@dataclass
class CharacterProject:
    identity: CharacterIdentity = field(default_factory=CharacterIdentity)
    sprite_path: str = ""
    portrait_path: str = ""
    schedules: Dict[str, str] = field(default_factory=lambda: {
        "rain": "0600 SeedShop 38 18 2/1300 Saloon 12 18 2/2000 Town 42 75 2",
        "spring": "0600 Forest 48 42 2/1200 Town 22 20 2/1700 Saloon 14 18 2/2100 Town 42 75 2",
        "summer": "0600 Beach 28 32 2/1300 Town 42 75 2/1800 Saloon 12 18 2/2200 Town 42 75 2",
        "fall": "0600 Forest 32 18 2/1200 SeedShop 38 18 2/1700 Saloon 14 18 2/2100 Town 42 75 2",
        "winter": "0600 ArchaeologyHouse 18 10 2/1400 Saloon 12 18 2/2000 Town 42 75 2",
    })
    dialogue: Dict[str, str] = field(default_factory=lambda: {
        "Introduction": "Greetings. I am Galahad. It is an honor to make your acquaintance in this valley.",
        "Mon": "Spring brings new life to the soil. Honest labor brings a clear conscience.",
        "Tue": "Spring brings new life to the soil. Honest labor brings a clear conscience.",
        "Wed": "Spring brings new life to the soil. Honest labor brings a clear conscience.",
        "Thu": "Spring brings new life to the soil. Honest labor brings a clear conscience.",
        "Fri": "Spring brings new life to the soil. Honest labor brings a clear conscience.",
        "Sat": "Spring brings new life to the soil. Honest labor brings a clear conscience.",
        "Sun": "Spring brings new life to the soil. Honest labor brings a clear conscience.",
        "summer_Mon": "The summer heat is unyielding, but duty does not pause for warmth.",
        "summer_Wed": "The summer heat is unyielding, but duty does not pause for warmth.",
        "summer_Fri": "The summer heat is unyielding, but duty does not pause for warmth.",
        "fall_Mon": "The harvest festival approaches. It is a good season to celebrate community.",
        "fall_Wed": "The harvest festival approaches. It is a good season to celebrate community.",
        "fall_Fri": "The harvest festival approaches. It is a good season to celebrate community.",
        "winter_Mon": "Cold winds test one's resolve. Keep the hearth burning bright.",
        "winter_Wed": "Cold winds test one's resolve. Keep the hearth burning bright.",
        "winter_Fri": "Cold winds test one's resolve. Keep the hearth burning bright.",
        "Rainy": "The rain nourishes the fields without requiring our labor. A blessing in disguise.",
    })
    loved_gifts: List[str] = field(default_factory=lambda: ["Emerald", "Ruby", "Diamond", "Wine", "Solar Essence"])
    liked_gifts: List[str] = field(default_factory=lambda: ["Apple", "Bread", "Salad", "Cheese", "Quartz"])
    disliked_gifts: List[str] = field(default_factory=lambda: ["Clay", "Sap", "Wild Horseradish", "Copper Ore"])
    hated_gifts: List[str] = field(default_factory=lambda: ["Trash", "Broken Glasses", "Soggy Newspaper", "Void Essence"])
    loved_speech: str = "Such a magnificent gift! You honor me greatly with your generosity."
    liked_speech: str = "Thank you kindly for this thoughtful item."
    disliked_speech: str = "...I appreciate the thought, nonetheless."
    hated_speech: str = "...I must question why you would present this to me."
    animations: Dict[str, Dict[str, str]] = field(default_factory=lambda: {
        "flute_patio": {"Interval": "175", "Frames": "16, 17, 18, 19", "Loop": "true"},
        "gaming": {"Interval": "200", "Frames": "20, 21, 22, 23", "Loop": "true"},
        "band_dance": {"Interval": "150", "Frames": "34, 35, 34, 35", "Loop": "true"},
        "wedding_ceremony": {"Interval": "250", "Frames": "36, 37, 38, 39", "Loop": "false"},
        "flower_dance": {"Interval": "175", "Frames": "40, 41, 42, 43, 44, 45, 46, 47", "Loop": "true"},
        "sleep_pose": {"Interval": "1000", "Frames": "52", "Loop": "false"},
    })

    def to_xml_element(self) -> ET.Element:
        root = ET.Element("CharacterProject", Version=self.identity.version)

        # Identity
        id_elem = ET.SubElement(root, "Identity")
        ET.SubElement(id_elem, "InternalName").text = self.identity.internal_name
        ET.SubElement(id_elem, "DisplayName").text = self.identity.display_name
        ET.SubElement(id_elem, "Author").text = self.identity.author
        ET.SubElement(id_elem, "Gender").text = self.identity.gender
        ET.SubElement(id_elem, "Age").text = self.identity.age
        ET.SubElement(id_elem, "Manner").text = self.identity.manners
        ET.SubElement(id_elem, "SocialAnxiety").text = self.identity.social_anxiety
        ET.SubElement(id_elem, "Optimism").text = self.identity.optimism
        ET.SubElement(id_elem, "CanBeRomanced").text = str(self.identity.can_be_romanced).lower()
        ET.SubElement(id_elem, "Birthday", Season=self.identity.birthday_season, Day=str(self.identity.birthday_day))
        ET.SubElement(id_elem, "Home", Location=self.identity.home_location, X=str(self.identity.home_x), Y=str(self.identity.home_y), Direction=self.identity.home_direction)

        # Visual Assets
        assets_elem = ET.SubElement(root, "VisualAssets")
        ET.SubElement(assets_elem, "SpriteSheet", Path=self.sprite_path, Width="64", Height="448", GroundBaseline="32")
        ET.SubElement(assets_elem, "PortraitSheet", Path=self.portrait_path, Width="256", Height="320")

        # Animation Descriptors
        anim_elem = ET.SubElement(root, "AnimationDescriptions")
        for anim_name, props in self.animations.items():
            ET.SubElement(anim_elem, "Animation", Name=anim_name, Interval=props.get("Interval", "175"), Frames=props.get("Frames", ""), Loop=props.get("Loop", "true"))

        # Schedules
        sched_elem = ET.SubElement(root, "Schedules")
        for key, val in self.schedules.items():
            item = ET.SubElement(sched_elem, "Schedule", Key=key)
            item.text = val

        # Dialogue
        dlg_elem = ET.SubElement(root, "Dialogue")
        for key, val in self.dialogue.items():
            item = ET.SubElement(dlg_elem, "Line", Key=key)
            item.text = val

        # Gift Tastes
        gifts_elem = ET.SubElement(root, "GiftTastes")
        
        loved_elem = ET.SubElement(gifts_elem, "Loved", Speech=self.loved_speech)
        for itm in self.loved_gifts:
            ET.SubElement(loved_elem, "Item").text = itm

        liked_elem = ET.SubElement(gifts_elem, "Liked", Speech=self.liked_speech)
        for itm in self.liked_gifts:
            ET.SubElement(liked_elem, "Item").text = itm

        disliked_elem = ET.SubElement(gifts_elem, "Disliked", Speech=self.disliked_speech)
        for itm in self.disliked_gifts:
            ET.SubElement(disliked_elem, "Item").text = itm

        hated_elem = ET.SubElement(gifts_elem, "Hated", Speech=self.hated_speech)
        for itm in self.hated_gifts:
            ET.SubElement(hated_elem, "Item").text = itm

        return root

    def to_xml_string(self) -> str:
        return prettify_xml(self.to_xml_element())

    def save_xml(self, file_path: Path) -> None:
        xml_str = self.to_xml_string()
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(xml_str)

    @classmethod
    def from_xml_file(cls, file_path: Path) -> CharacterProject:
        tree = ET.parse(file_path)
        return cls._parse_element_tree(tree.getroot())

    @classmethod
    def from_xml_string(cls, xml_str: str) -> CharacterProject:
        root = ET.fromstring(xml_str)
        return cls._parse_element_tree(root)

    @classmethod
    def _parse_element_tree(cls, root: ET.Element) -> CharacterProject:
        proj = cls()

        id_elem = root.find("Identity")
        if id_elem is not None:
            proj.identity.internal_name = id_elem.findtext("InternalName", "Galahad")
            proj.identity.display_name = id_elem.findtext("DisplayName", "Sir Galahad")
            proj.identity.author = id_elem.findtext("Author", "ModAuthor")
            proj.identity.gender = id_elem.findtext("Gender", "Male")
            proj.identity.age = id_elem.findtext("Age", "Adult")
            proj.identity.manners = id_elem.findtext("Manner", "Polite")
            proj.identity.social_anxiety = id_elem.findtext("SocialAnxiety", "Neutral")
            proj.identity.optimism = id_elem.findtext("Optimism", "Positive")
            proj.identity.can_be_romanced = id_elem.findtext("CanBeRomanced", "true").lower() == "true"

            bday = id_elem.find("Birthday")
            if bday is not None:
                proj.identity.birthday_season = bday.attrib.get("Season", "summer")
                proj.identity.birthday_day = int(bday.attrib.get("Day", "14"))

            home = id_elem.find("Home")
            if home is not None:
                proj.identity.home_location = home.attrib.get("Location", "Town")
                proj.identity.home_x = int(home.attrib.get("X", "42"))
                proj.identity.home_y = int(home.attrib.get("Y", "75"))
                proj.identity.home_direction = home.attrib.get("Direction", "down")

        assets_elem = root.find("VisualAssets")
        if assets_elem is not None:
            s_elem = assets_elem.find("SpriteSheet")
            if s_elem is not None:
                proj.sprite_path = s_elem.attrib.get("Path", "")
            p_elem = assets_elem.find("PortraitSheet")
            if p_elem is not None:
                proj.portrait_path = p_elem.attrib.get("Path", "")

        anim_elem = root.find("AnimationDescriptions")
        if anim_elem is not None:
            proj.animations = {}
            for anim in anim_elem.findall("Animation"):
                name = anim.attrib.get("Name", "")
                if name:
                    proj.animations[name] = {
                        "Interval": anim.attrib.get("Interval", "175"),
                        "Frames": anim.attrib.get("Frames", ""),
                        "Loop": anim.attrib.get("Loop", "true")
                    }

        sched_elem = root.find("Schedules")
        if sched_elem is not None:
            proj.schedules = {}
            for sch in sched_elem.findall("Schedule"):
                k = sch.attrib.get("Key", "")
                if k and sch.text:
                    proj.schedules[k] = sch.text.strip()

        dlg_elem = root.find("Dialogue")
        if dlg_elem is not None:
            proj.dialogue = {}
            for line in dlg_elem.findall("Line"):
                k = line.attrib.get("Key", "")
                if k and line.text:
                    proj.dialogue[k] = line.text.strip()

        gifts_elem = root.find("GiftTastes")
        if gifts_elem is not None:
            loved = gifts_elem.find("Loved")
            if loved is not None:
                proj.loved_speech = loved.attrib.get("Speech", "")
                proj.loved_gifts = [item.text.strip() for item in loved.findall("Item") if item.text]

            liked = gifts_elem.find("Liked")
            if liked is not None:
                proj.liked_speech = liked.attrib.get("Speech", "")
                proj.liked_gifts = [item.text.strip() for item in liked.findall("Item") if item.text]

            disliked = gifts_elem.find("Disliked")
            if disliked is not None:
                proj.disliked_speech = disliked.attrib.get("Speech", "")
                proj.disliked_gifts = [item.text.strip() for item in disliked.findall("Item") if item.text]

            hated = gifts_elem.find("Hated")
            if hated is not None:
                proj.hated_speech = hated.attrib.get("Speech", "")
                proj.hated_gifts = [item.text.strip() for item in hated.findall("Item") if item.text]

        return proj

    def build_content_patcher_package(self, target_dir: Path) -> Path:
        """Compiles the character project directly into a valid Content Patcher mod."""
        internal_id = self.identity.internal_name.replace(" ", "")
        display = self.identity.display_name
        author = self.identity.author or "ModAuthor"
        version = self.identity.version or "1.0.0"

        mod_root = target_dir / f"[CP] {display}"
        if mod_root.exists():
            shutil.rmtree(mod_root)

        assets_dir = mod_root / "assets"
        portraits_dir = mod_root / "portraits"
        dialogue_dir = mod_root / "dialogue"
        schedules_dir = mod_root / "schedules"
        data_dir = mod_root / "data"
        i18n_dir = mod_root / "i18n"

        for d in [assets_dir, portraits_dir, dialogue_dir, schedules_dir, data_dir, i18n_dir]:
            d.mkdir(parents=True, exist_ok=True)

        # 1. Save internal XML definition in mod root for persistent round-tripping
        self.save_xml(mod_root / "character_project.xml")

        # 2. Copy or Generate Sprite Sheet
        dest_sprite = assets_dir / f"{internal_id}.png"
        if self.sprite_path and Path(self.sprite_path).exists():
            shutil.copyfile(self.sprite_path, dest_sprite)
        else:
            dummy = Image.new("RGBA", (64, 448), (0, 0, 0, 0))
            dummy.save(dest_sprite)

        # 3. Copy or Generate Portrait Sheet
        dest_port = portraits_dir / f"{internal_id}.png"
        if self.portrait_path and Path(self.portrait_path).exists():
            shutil.copyfile(self.portrait_path, dest_port)
        else:
            dummy_p = Image.new("RGBA", (256, 320), (0, 0, 0, 0))
            dummy_p.save(dest_port)

        # 4. Write manifest.json
        manifest = {
            "Name": f"{display} NPC",
            "Author": author,
            "Version": version,
            "Description": f"Adds {display} as a custom standalone Stardew Valley NPC.",
            "UniqueID": f"{author}.{internal_id}NPC",
            "ContentPackFor": {
                "UniqueID": "Pathoschild.ContentPatcher"
            }
        }
        with open(mod_root / "manifest.json", "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        # 5. Write dialogue/{{internal_id}}.json
        with open(dialogue_dir / f"{internal_id}.json", "w", encoding="utf-8") as f:
            json.dump(self.dialogue, f, indent=2)

        # 6. Write schedules/{{internal_id}}.json
        with open(schedules_dir / f"{internal_id}.json", "w", encoding="utf-8") as f:
            json.dump(self.schedules, f, indent=2)

        # 7. Write animation descriptions if present
        anim_dict = {}
        for name, p in self.animations.items():
            raw_frames = [int(x.strip()) for x in p.get("Frames", "").split(",") if x.strip().isdigit()]
            interval = int(p.get("Interval", "175"))
            loop = p.get("Loop", "true").lower() == "true"
            anim_dict[name] = {
                "FrameInterval": interval,
                "Frames": raw_frames,
                "Loop": loop
            }
        with open(data_dir / "animationDescriptions.json", "w", encoding="utf-8") as f:
            json.dump(anim_dict, f, indent=2)

        # 8. Write i18n/default.json
        with open(i18n_dir / "default.json", "w", encoding="utf-8") as f:
            json.dump({"name": display, "description": f"Resident of Stardew Valley."}, f, indent=2)

        # 9. Write content.json
        loved_str = ", ".join(self.loved_gifts)
        liked_str = ", ".join(self.liked_gifts)
        disliked_str = ", ".join(self.disliked_gifts)
        hated_str = ", ".join(self.hated_gifts)

        content_json = {
            "Format": "2.0.0",
            "Changes": [
                {
                    "Action": "Load",
                    "Target": f"Characters/{internal_id}",
                    "FromFile": f"assets/{internal_id}.png"
                },
                {
                    "Action": "Load",
                    "Target": f"Portraits/{internal_id}",
                    "FromFile": f"portraits/{internal_id}.png"
                },
                {
                    "Action": "Load",
                    "Target": f"Characters/Dialogue/{internal_id}",
                    "FromFile": f"dialogue/{internal_id}.json"
                },
                {
                    "Action": "Load",
                    "Target": f"Characters/schedules/{internal_id}",
                    "FromFile": f"schedules/{internal_id}.json"
                },
                {
                    "Action": "EditData",
                    "Target": "Data/animationDescriptions",
                    "TargetField": [internal_id],
                    "FromFile": "data/animationDescriptions.json"
                },
                {
                    "Action": "EditData",
                    "Target": "Data/Characters",
                    "Entries": {
                        internal_id: {
                            "DisplayName": display,
                            "BirthSeason": self.identity.birthday_season,
                            "BirthDay": self.identity.birthday_day,
                            "Gender": self.identity.gender,
                            "Age": self.identity.age,
                            "Manner": self.identity.manners,
                            "SocialAnxiety": self.identity.social_anxiety,
                            "Optimism": self.identity.optimism,
                            "HomeRegion": "Town",
                            "CanBeRomanced": self.identity.can_be_romanced,
                            "Home": [
                                {
                                    "Location": self.identity.home_location,
                                    "Tile": {
                                        "X": self.identity.home_x,
                                        "Y": self.identity.home_y
                                    },
                                    "Direction": self.identity.home_direction
                                }
                            ]
                        }
                    }
                },
                {
                    "Action": "EditData",
                    "Target": "Data/NPCGiftTastes",
                    "Entries": {
                        internal_id: f"{self.loved_speech}/{loved_str}//{self.liked_speech}/{liked_str}//{self.disliked_speech}/{disliked_str}//{self.hated_speech}/{hated_str}//"
                    }
                }
            ]
        }
        with open(mod_root / "content.json", "w", encoding="utf-8") as f:
            json.dump(content_json, f, indent=2)

        return mod_root

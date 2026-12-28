// Data blocks usable in MDX without an import (S42; S43: city, guild, market, cosmetics, guides; S97: mounts; S131:
// arena, PvP events, VIP, premium items; S132: class outfits; WIKI-3: guild progress, contract sets, the in-game
// bestiary, the wandering merchant, the map legend; 2026-12-27: fishing, pets, the cauldron, party grounds).
import ArenaTable from "./ArenaTable.astro";
import AuctionTable from "./AuctionTable.astro";
import BestiaryBook from "./BestiaryBook.astro";
import BlessingTable from "./BlessingTable.astro";
import CalendarTable from "./CalendarTable.astro";
import CapsTable from "./CapsTable.astro";
import CauldronTable from "./CauldronTable.astro";
import CityGallery from "./CityGallery.astro";
import CityNpcs from "./CityNpcs.astro";
import ClassStartTable from "./ClassStartTable.astro";
import ContractTable from "./ContractTable.astro";
import CosmeticsGrid from "./CosmeticsGrid.astro";
import DailySetTable from "./DailySetTable.astro";
import ElementList from "./ElementList.astro";
import ElixirTable from "./ElixirTable.astro";
import EventClock from "./EventClock.astro";
import EventSchedule from "./EventSchedule.astro";
import ExpChart from "./ExpChart.astro";
import ExpDiffChart from "./ExpDiffChart.astro";
import FishingTable from "./FishingTable.astro";
import GroundsTable from "./GroundsTable.astro";
import GuildProgressTable from "./GuildProgressTable.astro";
import GuildRanksTable from "./GuildRanksTable.astro";
import GuildFeasts from "./GuildFeasts.astro";
import GuildSkillsTable from "./GuildSkillsTable.astro";
import KeybindTable from "./KeybindTable.astro";
import LevelBandStrip from "./LevelBandStrip.astro";
import LevelPath from "./LevelPath.astro";
import MapLegend from "./MapLegend.astro";
import MonsterExpTable from "./MonsterExpTable.astro";
import MountTable from "./MountTable.astro";
import OilTable from "./OilTable.astro";
import PartyShareTable from "./PartyShareTable.astro";
import PassList from "./PassList.astro";
import PetTable from "./PetTable.astro";
import PotionTable from "./PotionTable.astro";
import PremiumItems from "./PremiumItems.astro";
import PvpMatrix from "./PvpMatrix.astro";
import ReductionTable from "./ReductionTable.astro";
import Reset from "./Reset.astro";
import StatFormulaTable from "./StatFormulaTable.astro";
import TitleTable from "./TitleTable.astro";
import TravelStops from "./TravelStops.astro";
import UpgradeChances from "./UpgradeChances.astro";
import VariantTable from "./VariantTable.astro";
import VipBenefits from "./VipBenefits.astro";
import WandererTable from "./WandererTable.astro";
import When from "./When.astro";
import WayTable from "./WayTable.astro";
import WeekGoals from "./WeekGoals.astro";
import ZoneCards from "./ZoneCards.astro";

export const BLOCKS = {
  ArenaTable,
  AuctionTable,
  BestiaryBook,
  BlessingTable,
  CalendarTable,
  CapsTable,
  CauldronTable,
  CityGallery,
  CityNpcs,
  ClassStartTable,
  ContractTable,
  CosmeticsGrid,
  DailySetTable,
  ElementList,
  ElixirTable,
  EventClock,
  EventSchedule,
  ExpChart,
  ExpDiffChart,
  FishingTable,
  GroundsTable,
  GuildProgressTable,
  GuildRanksTable,
  GuildFeasts,
  GuildSkillsTable,
  OilTable,
  KeybindTable,
  LevelBandStrip,
  LevelPath,
  MapLegend,
  MonsterExpTable,
  MountTable,
  PartyShareTable,
  PassList,
  PetTable,
  PotionTable,
  PremiumItems,
  PvpMatrix,
  ReductionTable,
  Reset,
  StatFormulaTable,
  TitleTable,
  TravelStops,
  UpgradeChances,
  VariantTable,
  VipBenefits,
  WandererTable,
  When,
  WayTable,
  WeekGoals,
  ZoneCards,
};

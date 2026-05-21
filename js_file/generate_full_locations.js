import fs from "fs";
import fetch from "node-fetch";

const BASE_URL = "https://psgc.cloud/api";

// helper function to fetch JSON with error handling
async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP error! ${res.status} - ${url}`);
  return res.json();
}

async function buildData() {
  console.log("📥 Downloading PH locations per region...");

  // kunin lahat ng regions
  const regions = await fetchJSON(`${BASE_URL}/regions`);

  for (const region of regions) {
    console.log(`🌍 Region: ${region.name}`);

    let regionData = {
      code: region.code,
      name: region.name,
      provinces: [],
    };

    // kunin lahat ng provinces per region
    const provinces = await fetchJSON(`${BASE_URL}/regions/${region.code}/provinces`);

    for (const province of provinces) {
      console.log(`   🏞 Province: ${province.name}`);
      let provinceData = {
        code: province.code,
        name: province.name,
        citiesMunicipalities: [],
      };

      // kunin lahat ng cities/municipalities per province
      const cities = await fetchJSON(`${BASE_URL}/provinces/${province.code}/cities-municipalities`);

      for (const city of cities) {
        console.log(`      🏙 City/Municipality: ${city.name}`);
        let cityData = {
          code: city.code,
          name: city.name,
          barangays: [],
        };

        // kunin lahat ng barangays per city/municipality
        try {
          const barangays = await fetchJSON(`${BASE_URL}/cities-municipalities/${city.code}/barangays`);
          cityData.barangays = barangays.map((b) => ({
            code: b.code,
            name: b.name,
          }));
        } catch (err) {
          console.error(`❌ Error fetching barangays for ${city.name}: ${err.message}`);
        }

        provinceData.citiesMunicipalities.push(cityData);

        // add delay para di ma-429 agad
        await new Promise((r) => setTimeout(r, 1200));
      }

      regionData.provinces.push(provinceData);
    }

    // save JSON per region
    fs.writeFileSync(
      `region-${region.code}.json`,
      JSON.stringify(regionData, null, 2),
      "utf-8"
    );

    console.log(`✅ Saved region ${region.name} to region-${region.code}.json`);
  }

  console.log("🎉 All regions downloaded (separate JSON files)!");
}

buildData().catch((err) => console.error("❌ Error:", err));

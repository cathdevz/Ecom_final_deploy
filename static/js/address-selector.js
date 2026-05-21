// Address selector functionality for signup forms with cascading dropdowns
class AddressSelector {
    constructor() {
        this.regions = [];
        this.init();
    }

    async init() {
        try {
            await this.loadRegions();
            this.setupAddressSelectors();
        } catch (error) {
            console.error('Failed to initialize address selector:', error);
        }
    }

    async loadRegions() {
        try {
            // Load all region files
            const regionFiles = [
                'region-0100000000.json', 'region-0200000000.json', 'region-0300000000.json',
                'region-0400000000.json', 'region-0500000000.json', 'region-0600000000.json',
                'region-0700000000.json', 'region-0800000000.json', 'region-0900000000.json',
                'region-1000000000.json', 'region-1100000000.json', 'region-1200000000.json',
                'region-1300000000.json', 'region-1400000000.json', 'region-1600000000.json',
                'region-1700000000.json', 'region-1900000000.json'
            ];

            for (const file of regionFiles) {
                try {
                    const response = await fetch(`/static/regions/${file}`);
                    if (response.ok) {
                        const region = await response.json();
                        this.regions.push(region);
                    }
                } catch (err) {
                    console.warn(`Failed to load region file ${file}:`, err);
                }
            }
        } catch (error) {
            console.error('Error loading regions:', error);
        }
    }

    setupAddressSelectors() {
        // Setup seller address selectors
        this.setupCascadingDropdowns('seller');
        
        // Setup rider address selectors
        this.setupCascadingDropdowns('rider');
    }

    setupCascadingDropdowns(prefix) {
        const regionSelect = document.getElementById(`${prefix}-region`);
        const provinceSelect = document.getElementById(`${prefix}-province`);
        const citySelect = document.getElementById(`${prefix}-city`);
        const barangaySelect = document.getElementById(`${prefix}-barangay`);
        const fullAddressInput = document.getElementById(`${prefix}-full-address`);

        if (!regionSelect || !provinceSelect || !citySelect || !barangaySelect) {
            console.warn(`Missing address selectors for ${prefix}`);
            return;
        }

        // Populate regions
        this.populateRegions(regionSelect);

        // Region change event
        regionSelect.addEventListener('change', () => {
            const selectedRegion = this.regions.find(r => r.name === regionSelect.value);
            this.populateProvinces(provinceSelect, selectedRegion);
            this.clearSelect(citySelect);
            this.clearSelect(barangaySelect);
            this.updateFullAddress(prefix);
        });

        // Province change event
        provinceSelect.addEventListener('change', () => {
            const selectedRegion = this.regions.find(r => r.name === regionSelect.value);
            const selectedProvince = selectedRegion?.provinces?.find(p => p.name === provinceSelect.value);
            this.populateCities(citySelect, selectedProvince);
            this.clearSelect(barangaySelect);
            this.updateFullAddress(prefix);
        });

        // City change event
        citySelect.addEventListener('change', () => {
            const selectedRegion = this.regions.find(r => r.name === regionSelect.value);
            const selectedProvince = selectedRegion?.provinces?.find(p => p.name === provinceSelect.value);
            const selectedCity = selectedProvince?.citiesMunicipalities?.find(c => c.name === citySelect.value);
            this.populateBarangays(barangaySelect, selectedCity);
            this.updateFullAddress(prefix);
        });

        // Barangay change event
        barangaySelect.addEventListener('change', () => {
            this.updateFullAddress(prefix);
        });
    }

    populateRegions(regionSelect) {
        regionSelect.innerHTML = '<option value="">Select Region</option>';
        
        this.regions.forEach(region => {
            const option = document.createElement('option');
            option.value = region.name;
            option.textContent = region.name;
            regionSelect.appendChild(option);
        });
    }

    populateProvinces(provinceSelect, region) {
        provinceSelect.innerHTML = '<option value="">Select Province</option>';
        provinceSelect.disabled = !region;

        if (!region || !region.provinces) return;

        region.provinces.forEach(province => {
            const option = document.createElement('option');
            option.value = province.name;
            option.textContent = province.name;
            provinceSelect.appendChild(option);
        });
    }

    populateCities(citySelect, province) {
        citySelect.innerHTML = '<option value="">Select City/Municipality</option>';
        citySelect.disabled = !province;

        if (!province || !province.citiesMunicipalities) return;

        province.citiesMunicipalities.forEach(city => {
            const option = document.createElement('option');
            option.value = city.name;
            option.textContent = city.name;
            citySelect.appendChild(option);
        });
    }

    populateBarangays(barangaySelect, city) {
        barangaySelect.innerHTML = '<option value="">Select Barangay</option>';
        barangaySelect.disabled = !city;

        if (!city || !city.barangays) return;

        city.barangays.forEach(barangay => {
            const option = document.createElement('option');
            option.value = barangay.name;
            option.textContent = barangay.name;
            barangaySelect.appendChild(option);
        });
    }

    clearSelect(selectElement) {
        selectElement.innerHTML = '<option value="">Select...</option>';
        selectElement.disabled = true;
    }

    updateFullAddress(prefix) {
        const regionSelect = document.getElementById(`${prefix}-region`);
        const provinceSelect = document.getElementById(`${prefix}-province`);
        const citySelect = document.getElementById(`${prefix}-city`);
        const barangaySelect = document.getElementById(`${prefix}-barangay`);
        const fullAddressInput = document.getElementById(`${prefix}-full-address`);

        if (!fullAddressInput) return;

        const region = regionSelect.value;
        const province = provinceSelect.value;
        const city = citySelect.value;
        const barangay = barangaySelect.value;

        if (region && province && city && barangay) {
            const fullAddress = `${region}, ${province}, ${city}, ${barangay}`;
            fullAddressInput.value = fullAddress;
        } else {
            fullAddressInput.value = '';
        }
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    new AddressSelector();
});

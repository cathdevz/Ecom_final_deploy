// Shopee-style Address Selector with Modal and Search
class AddressSelector {
    constructor() {
        this.allRegions = [];
        this.selectedData = {
            region: null,
            province: null,
            city: null,
            barangay: null
        };
        this.currentLevel = 'region';
        this.searchResults = [];
        this.isSearching = false;
        // Hold NCR cities when skipping province
        this.ncrCities = [];
        
        // Static list of Philippine regions (fallback if JSON loading fails)
        this.staticRegions = [
            { code: '0100000000', name: 'Region I (Ilocos Region)' },
            { code: '0200000000', name: 'Region II (Cagayan Valley)' },
            { code: '0300000000', name: 'Region III (Central Luzon)' },
            { code: '0400000000', name: 'Region IV-A (CALABARZON)' },
            { code: '0500000000', name: 'Region V (Bicol Region)' },
            { code: '0600000000', name: 'Region VI (Western Visayas)' },
            { code: '0700000000', name: 'Region VII (Central Visayas)' },
            { code: '0800000000', name: 'Region VIII (Eastern Visayas)' },
            { code: '0900000000', name: 'Region IX (Zamboanga Peninsula)' },
            { code: '1000000000', name: 'Region X (Northern Mindanao)' },
            { code: '1100000000', name: 'Region XI (Davao Region)' },
            { code: '1200000000', name: 'Region XII (SOCCSKSARGEN)' },
            { code: '1300000000', name: 'National Capital Region (NCR)' },
            { code: '1400000000', name: 'Cordillera Administrative Region (CAR)' },
            { code: '1600000000', name: 'Region XIII (Caraga)' },
            { code: '1700000000', name: 'Region IV-B (MIMAROPA)' },
            { code: '1900000000', name: 'Bangsamoro Autonomous Region in Muslim Mindanao (BARMM)' }
        ];
        
        this.initializeElements();
        this.attachEventListeners();
        this.loadRegions();
    }

    initializeElements() {
        try {
            this.addressSelector = document.getElementById('addressSelector');
            this.selectedAddress = document.getElementById('selectedAddress');
            this.modal = document.getElementById('addressModal');
            this.modalTitle = document.getElementById('modalTitle');
            this.modalBack = document.getElementById('modalBack');
            this.modalClose = document.getElementById('modalClose');
            this.locationSearch = document.getElementById('locationSearch');
            this.breadcrumb = document.getElementById('breadcrumb');
            this.selectedSection = document.getElementById('selectedSection');
            this.selectedItems = document.getElementById('selectedItems');
            this.resetSelection = document.getElementById('resetSelection');
            this.locationList = document.getElementById('locationList');
            this.modalFooter = document.getElementById('modalFooter');
            this.confirmSelection = document.getElementById('confirmSelection');
            
            // Validate that all required elements exist
            const requiredElements = [
                { name: 'addressSelector', el: this.addressSelector },
                { name: 'modal', el: this.modal },
                { name: 'locationList', el: this.locationList }
            ];
            
            const missing = requiredElements.filter(item => !item.el).map(item => item.name);
            if (missing.length > 0) {
                console.warn('⚠️ Missing required elements:', missing);
            }
        } catch (error) {
            console.error('❌ Error initializing elements:', error);
        }
    }

    attachEventListeners() {
        try {
            // Address selector button
            if (this.addressSelector) {
                this.addressSelector.addEventListener('click', () => this.openModal());
            }
            
            // Modal controls
            if (this.modalBack) {
                this.modalBack.addEventListener('click', () => this.goBack());
            }
            if (this.modalClose) {
                this.modalClose.addEventListener('click', () => this.closeModal());
            }
            if (this.resetSelection) {
                this.resetSelection.addEventListener('click', () => this.resetSelections());
            }
            if (this.confirmSelection) {
                this.confirmSelection.addEventListener('click', () => {
                    try {
                        // Update the hidden address field before closing
                        this.updateHiddenAddressField();
                        this.closeModal();
                    } catch (error) {
                        console.error('❌ Error confirming selection:', error);
                    }
                });
            }
            
            // Search functionality
            if (this.locationSearch) {
                this.locationSearch.addEventListener('input', (e) => {
                    try {
                        this.handleSearch(e.target.value);
                    } catch (error) {
                        console.error('❌ Error handling search:', error);
                    }
                });
            }
            
            // Close modal on overlay click
            if (this.modal) {
                this.modal.addEventListener('click', (e) => {
                    if (e.target === this.modal) this.closeModal();
                });
            }
        } catch (error) {
            console.error('❌ Error attaching event listeners:', error);
        }
    }

    async loadRegions() {
        try {
            console.log('🔄 Loading regions...');
            
            // First try to load from JSON files
            const regionFiles = [
                '/regions/region-0100000000.json', '/regions/region-0200000000.json', '/regions/region-0300000000.json',
                '/regions/region-0400000000.json', '/regions/region-0500000000.json', '/regions/region-0600000000.json',
                '/regions/region-0700000000.json', '/regions/region-0800000000.json', '/regions/region-0900000000.json',
                '/regions/region-1000000000.json', '/regions/region-1100000000.json', '/regions/region-1200000000.json',
                '/regions/region-1300000000.json', '/regions/region-1400000000.json', '/regions/region-1600000000.json',
                '/regions/region-1700000000.json', '/regions/region-1900000000.json'
            ];

            let jsonLoaded = false;

            // Load all region data from JSON files
            for (const fileName of regionFiles) {
                try {
                    const response = await fetch(fileName);
                    if (response.ok) {
                        const regionData = await response.json();
                        this.allRegions.push(regionData);
                        jsonLoaded = true;
                        console.log(`✅ Added region: ${regionData.name}`);
                    }
                } catch (error) {
                    console.warn(`⚠️ Failed to load ${fileName}:`, error.message);
                }
            }

            // If JSON loading failed, use static list
            if (!jsonLoaded) {
                console.log('🔄 JSON loading failed, using static region list...');
                this.staticRegions.forEach(region => {
                    this.allRegions.push({
                        code: region.code,
                        name: region.name,
                        provinces: []
                    });
                });
            }

            console.log('🚀 Regions loaded successfully!');
        } catch (error) {
            console.error('❌ Error loading regions:', error);
            // Ultimate fallback - use static list
            this.staticRegions.forEach(region => {
                this.allRegions.push({
                    code: region.code,
                    name: region.name,
                    provinces: []
                });
            });
        }
    }

    async loadSavedAddress() {
        try {
            const addressFullField = document.getElementById('address_full');
            if (!addressFullField || !addressFullField.value) return;

            const saved = addressFullField.value.trim();
            if (!saved) return;

        // Parse the saved address string
        // Format: "Region Name, Province Name, City Name, Barangay Name"
        const parts = saved.split(',').map(p => p.trim()).filter(p => p);
        
        if (parts.length === 0) return;

        // Find and set region
        const regionName = parts[0];
        const region = this.allRegions.find(r => r.name === regionName);
        if (region) {
            this.selectedData.region = { code: region.code, name: region.name };
            
            // Load provinces for this region if not already loaded
            if ((!region.provinces || region.provinces.length === 0) && region.code !== '1300000000') {
                await this.loadProvinces(region.code);
            }
            
            // Load NCR cities if needed
            if (region.code === '1300000000' && (!this.ncrCities || this.ncrCities.length === 0)) {
                await this.loadCitiesForNCR(region.code);
            }
        }

        // Find and set province (skip for NCR)
        if (parts.length > 1 && this.selectedData.region?.code !== '1300000000') {
            const provinceName = parts[1];
            const province = this.selectedData.region?.code ? 
                this.allRegions.find(r => r.code === this.selectedData.region.code)?.provinces?.find(p => p.name === provinceName) : 
                null;
            if (province) {
                this.selectedData.province = { code: province.code, name: province.name };
                
                // Load cities for this province if not already loaded
                if (!province.citiesMunicipalities || province.citiesMunicipalities.length === 0) {
                    await this.loadCities(province.code);
                }
            }
        }

        // Find and set city
        if (parts.length > 1) {
            const cityName = this.selectedData.region?.code === '1300000000' ? parts[1] : (parts.length > 2 ? parts[2] : null);
            if (cityName) {
                let city = null;
                if (this.selectedData.region?.code === '1300000000') {
                    city = this.ncrCities?.find(c => c.name === cityName);
                } else {
                    city = this.selectedData.province ? 
                        this.allRegions.find(r => r.code === this.selectedData.region.code)?.provinces?.find(p => p.code === this.selectedData.province.code)?.citiesMunicipalities?.find(c => c.name === cityName) :
                        null;
                }
                if (city) {
                    this.selectedData.city = { code: city.code, name: city.name };
                    
                    // Load barangays for this city if not already loaded
                    if (!city.barangays || city.barangays.length === 0) {
                        await this.loadBarangays(city.code);
                    }
                }
            }
        }

        // Find and set barangay
        if (parts.length > 2) {
            const barangayName = this.selectedData.region?.code === '1300000000' ? (parts.length > 2 ? parts[2] : null) : (parts.length > 3 ? parts[3] : null);
            if (barangayName) {
                let city = null;
                if (this.selectedData.region?.code === '1300000000') {
                    city = this.ncrCities?.find(c => c.code === this.selectedData.city?.code);
                } else {
                    city = this.selectedData.province ? 
                        this.allRegions.find(r => r.code === this.selectedData.region.code)?.provinces?.find(p => p.code === this.selectedData.province.code)?.citiesMunicipalities?.find(c => c.code === this.selectedData.city?.code) :
                        null;
                }
                if (city) {
                    const barangay = city.barangays?.find(b => b.name === barangayName);
                    if (barangay) {
                        this.selectedData.barangay = { code: barangay.code, name: barangay.name };
                    }
                }
            }
        }
        } catch (error) {
            console.error('❌ Error loading saved address:', error);
            // Continue with empty selection if loading fails
        }
    }

    async openModal() {
        this.modal.style.display = 'flex';
        this.addressSelector.classList.add('active');
        this.currentLevel = 'region';
        this.isSearching = false;
        this.locationSearch.value = '';
        
        // Wait for regions to load before loading saved address
        if (this.allRegions.length === 0) {
            await this.loadRegions();
        }
        
        // Load saved address if it exists
        this.loadSavedAddress();
        
        this.updateModalContent();
        this.updateBreadcrumb();
        this.updateSelectedSection();
        // Always show footer; confirm is enabled/disabled via updateConfirmButton
        if (this.modalFooter) this.modalFooter.style.display = 'block';
        this.updateConfirmButton();
    }

    closeModal() {
        this.modal.style.display = 'none';
        this.addressSelector.classList.remove('active');
    }

    goBack() {
        if (this.isSearching) {
            this.isSearching = false;
            this.locationSearch.value = '';
            this.updateModalContent();
            return;
        }

        const levels = ['region', 'province', 'city', 'barangay'];
        const currentIndex = levels.indexOf(this.currentLevel);
        
        if (currentIndex > 0) {
            this.currentLevel = levels[currentIndex - 1];
            this.updateModalContent();
            this.updateBreadcrumb();
        }
    }

    resetSelections() {
        this.selectedData = {
            region: null,
            province: null,
            city: null,
            barangay: null
        };
        this.currentLevel = 'region';
        this.updateSelectedAddress();
        this.updateModalContent();
        this.updateBreadcrumb();
        this.updateSelectedSection();
        this.updateConfirmButton();
    }

    async handleSearch(query) {
        if (!query.trim()) {
            this.isSearching = false;
            this.updateModalContent();
            return;
        }

        // If searching at city level for NCR, ensure NCR cities are loaded first
        if (this.currentLevel === 'city' && this.selectedData.region?.code === '1300000000' && (!this.ncrCities || this.ncrCities.length === 0)) {
            await this.loadCitiesForNCR(this.selectedData.region.code);
        }

        this.isSearching = true;
        this.searchResults = this.performSearch(query);
        this.updateModalContent();
    }

    performSearch(query) {
        const results = [];
        const searchTerm = query.toLowerCase();

        switch (this.currentLevel) {
            case 'region': {
                this.allRegions.forEach(region => {
                    if (region.name.toLowerCase().includes(searchTerm)) {
                        results.push({ type: 'region', item: region, path: [region] });
                    }
                });
                break;
            }
            case 'province': {
                if (!this.selectedData.region) break;
                const region = this.allRegions.find(r => r.code === this.selectedData.region.code);
                (region?.provinces || []).forEach(province => {
                    if (province.name.toLowerCase().includes(searchTerm)) {
                        results.push({ type: 'province', item: province, path: [region, province] });
                    }
                });
                break;
            }
            case 'city': {
                const region = this.allRegions.find(r => r.code === this.selectedData.region?.code);
                if (this.selectedData.region?.code === '1300000000' && !this.selectedData.province) {
                    // NCR path: search in NCR cities directly
                    const manilaDistricts = [
                        'Binondo', 'Ermita', 'Intramuros', 'Malate', 'Paco', 'Pandacan',
                        'Port Area', 'Quiapo', 'Sampaloc', 'San Andres', 'San Miguel',
                        'San Nicolas', 'Santa Ana', 'Santa Cruz', 'Santa Mesa', 'Tondo'
                    ];
                    (this.ncrCities || []).forEach(city => {
                        let displayName = city.name;
                        if (manilaDistricts.includes(city.name)) {
                            displayName = `${city.name} (Manila)`;
                        }
                        if (displayName.toLowerCase().includes(searchTerm)) {
                            results.push({ type: 'city', item: city, path: [region, null, city] });
                        }
                    });
                } else if (this.selectedData.province) {
                    const province = region?.provinces?.find(p => p.code === this.selectedData.province.code);
                    (province?.citiesMunicipalities || []).forEach(city => {
                        if (city.name.toLowerCase().includes(searchTerm)) {
                            results.push({ type: 'city', item: city, path: [region, province, city] });
                        }
                    });
                }
                break;
            }
            case 'barangay': {
                if (!this.selectedData.city) break;
                const region = this.allRegions.find(r => r.code === this.selectedData.region?.code);
                let province = null;
                let city = null;
                if (this.selectedData.region?.code === '1300000000' && !this.selectedData.province) {
                    city = (this.ncrCities || []).find(c => c.code === this.selectedData.city.code);
                } else {
                    province = region?.provinces?.find(p => p.code === this.selectedData.province.code);
                    city = province?.citiesMunicipalities?.find(c => c.code === this.selectedData.city.code);
                }
                (city?.barangays || []).forEach(barangay => {
                    if (barangay.name.toLowerCase().includes(searchTerm)) {
                        results.push({ type: 'barangay', item: barangay, path: [region, province, city, barangay] });
                    }
                });
                break;
            }
        }

        return results.slice(0, 50);
    }

    async updateModalContent() {
        if (this.isSearching) {
            this.modalTitle.textContent = 'Search Results';
            this.modalBack.style.display = 'block';
            this.renderSearchResults();
        } else {
            this.modalBack.style.display = this.currentLevel === 'region' ? 'none' : 'block';
            await this.renderCurrentLevel();
        }
    }

    renderSearchResults() {
        this.locationList.innerHTML = '';

        if (this.searchResults.length === 0) {
            this.locationList.innerHTML = '<div class="no-results">No results found</div>';
            return;
        }

        this.searchResults.forEach(result => {
            const item = document.createElement('div');
            item.className = 'location-item';
            
            const pathText = result.path.filter(Boolean).map(p => p.name).join(' → ');
            
            item.innerHTML = `
                <span class="location-prefix">${result.type.charAt(0).toUpperCase()}</span>
                <div class="location-details">
                    <div class="location-name">${result.item.name}</div>
                    <div class="location-path">${pathText}</div>
                </div>
            `;

            item.addEventListener('click', () => {
                this.selectFromSearch(result);
            });

            this.locationList.appendChild(item);
        });
    }

    async selectFromSearch(result) {
        const [region, province, city, barangay] = result.path;
        
        // Set the selected data up to the search result level
        this.selectedData.region = region;
        this.selectedData.province = province || null;
        this.selectedData.city = city || null;
        this.selectedData.barangay = barangay || null;

        // Determine what level we selected and move to next level if possible
        let selectedLevel = 'region';
        if (barangay) selectedLevel = 'barangay';
        else if (city) selectedLevel = 'city';
        else if (province) selectedLevel = 'province';

        this.currentLevel = selectedLevel;
        
        // Load data for next level if needed
        await this.loadDataForNextLevel();

        // Move to next level or stay at current level
        const levels = ['region', 'province', 'city', 'barangay'];
        const currentIndex = levels.indexOf(selectedLevel);
        const nextLevel = levels[currentIndex + 1];
        
        if (nextLevel && this.hasNextLevelData()) {
            this.currentLevel = nextLevel;
        }

        // Clear search and update UI
        this.isSearching = false;
        this.locationSearch.value = '';
        this.updateSelectedAddress();
        await this.updateModalContent();
        this.updateBreadcrumb();
        this.updateSelectedSection();
        this.updateConfirmButton();
    }

    async renderCurrentLevel() {
        this.locationList.innerHTML = '';
        let items = [];
        let titleMap = {
            'region': 'Select Region',
            'province': 'Select Province',
            'city': 'Select City/Municipality',
            'barangay': 'Select Barangay'
        };

        this.modalTitle.textContent = titleMap[this.currentLevel];

        switch (this.currentLevel) {
            case 'region':
                items = this.allRegions.map(region => ({
                    code: region.code,
                    name: region.name,
                    prefix: region.name.charAt(0)
                }));
                break;

            case 'province':
                if (this.selectedData.region) {
                    const region = this.allRegions.find(r => r.code === this.selectedData.region.code);
                    // NCR: skip province and go straight to city
                    if (region?.code === '1300000000') {
                        // Pre-load NCR cities before switching to city level
                        if (!this.ncrCities || this.ncrCities.length === 0) {
                            await this.loadCitiesForNCR(region.code);
                        }
                        this.currentLevel = 'city';
                        await this.renderCurrentLevel();
                        this.updateBreadcrumb();
                        return;
                    }
                    if (region && region.provinces) {
                        items = region.provinces.map(province => ({
                            code: province.code,
                            name: province.name,
                            prefix: province.name.charAt(0)
                        }));
                    }
                }
                break;

            case 'city':
                if (this.selectedData.province) {
                    const region = this.allRegions.find(r => r.code === this.selectedData.region.code);
                    const province = region?.provinces?.find(p => p.code === this.selectedData.province.code);
                    if (province && province.citiesMunicipalities) {
                        items = province.citiesMunicipalities.map(city => ({
                            code: city.code,
                            name: city.name,
                            prefix: city.name.charAt(0)
                        }));
                    }
                } else if (this.selectedData.region?.code === '1300000000') {
                    // NCR path: use region-level cities
                    const manilaDistricts = [
                        'Binondo', 'Ermita', 'Intramuros', 'Malate', 'Paco', 'Pandacan',
                        'Port Area', 'Quiapo', 'Sampaloc', 'San Andres', 'San Miguel',
                        'San Nicolas', 'Santa Ana', 'Santa Cruz', 'Santa Mesa', 'Tondo'
                    ];
                    items = (this.ncrCities || []).map(city => {
                        let displayName = city.name;
                        if (manilaDistricts.includes(city.name)) {
                            displayName = `${city.name} (Manila)`;
                        }
                        return {
                            code: city.code,
                            name: displayName,
                            prefix: displayName.charAt(0)
                        };
                    });
                }
                break;

            case 'barangay':
                if (this.selectedData.city) {
                    const region = this.allRegions.find(r => r.code === this.selectedData.region.code);
                    let city = null;
                    if (this.selectedData.region?.code === '1300000000') {
                        city = (this.ncrCities || []).find(c => c.code === this.selectedData.city.code);
                    } else {
                        const province = region?.provinces?.find(p => p.code === this.selectedData.province.code);
                        city = province?.citiesMunicipalities?.find(c => c.code === this.selectedData.city.code);
                    }
                    if (city && city.barangays) {
                        items = city.barangays.map(barangay => ({
                            code: barangay.code,
                            name: barangay.name,
                            prefix: barangay.name.charAt(0)
                        }));
                    }
                }
                break;
        }

        // Sort items alphabetically
        items.sort((a, b) => a.name.localeCompare(b.name));

        items.forEach(item => {
            const element = document.createElement('div');
            element.className = 'location-item';
            
            const isSelected = this.selectedData[this.currentLevel]?.code === item.code;
            if (isSelected) {
                element.classList.add('selected');
            }

            element.innerHTML = `
                <span class="location-prefix">${item.prefix}</span>
                <span class="location-name">${item.name}</span>
                ${isSelected ? '<span class="check-icon">✓</span>' : ''}
            `;

            element.addEventListener('click', () => {
                this.selectItem(item);
            });

            this.locationList.appendChild(element);
        });
    }

    async selectItem(item) {
        this.selectedData[this.currentLevel] = item;

        // Clear subsequent selections
        const levels = ['region', 'province', 'city', 'barangay'];
        const currentIndex = levels.indexOf(this.currentLevel);
        for (let i = currentIndex + 1; i < levels.length; i++) {
            this.selectedData[levels[i]] = null;
        }

        // Load data for next level if needed
        await this.loadDataForNextLevel();

        // Move to next level (don't auto-close modal)
        const nextLevel = levels[currentIndex + 1];
        if (nextLevel && this.hasNextLevelData()) {
            this.currentLevel = nextLevel;
            await this.updateModalContent();
            this.updateBreadcrumb();
            this.updateSelectedSection();
        } else {
            // Update address but keep modal open
            this.updateSelectedAddress();
            this.updateSelectedSection();
        }
        
        // Show/hide confirm button based on selections
        this.updateConfirmButton();
    }

    async loadDataForNextLevel() {
        // Load provinces if region is selected but no provinces loaded
        if (this.currentLevel === 'region' && this.selectedData.region) {
            const region = this.allRegions.find(r => r.code === this.selectedData.region.code);
            if (region && (!region.provinces || region.provinces.length === 0)) {
                await this.loadProvinces(region.code);
            }
            // NCR: ensure cities are loaded directly
            if (region?.code === '1300000000' && (!this.ncrCities || this.ncrCities.length === 0)) {
                await this.loadCitiesForNCR(region.code);
            }
        }

        // Load cities if province is selected but no cities loaded
        if (this.currentLevel === 'province' && this.selectedData.province) {
            const region = this.allRegions.find(r => r.code === this.selectedData.region.code);
            const province = region?.provinces?.find(p => p.code === this.selectedData.province.code);
            if (province && (!province.citiesMunicipalities || province.citiesMunicipalities.length === 0)) {
                await this.loadCities(this.selectedData.province.code);
            }
        }

        // Load barangays if city is selected but no barangays loaded
        if (this.currentLevel === 'city' && this.selectedData.city) {
            let city;
            const region = this.allRegions.find(r => r.code === this.selectedData.region.code);

            if (this.selectedData.region?.code === '1300000000') {
                // NCR path
                city = (this.ncrCities || []).find(c => c.code === this.selectedData.city.code);
            } else {
                // Standard path
                const province = region?.provinces?.find(p => p.code === this.selectedData.province.code);
                city = province?.citiesMunicipalities?.find(c => c.code === this.selectedData.city.code);
            }

            if (city && (!city.barangays || city.barangays.length === 0)) {
                await this.loadBarangays(this.selectedData.city.code);
            }
        }
    }

    hasNextLevelData() {
        switch (this.currentLevel) {
            case 'region':
                if (!this.selectedData.region) return false;
                const region = this.allRegions.find(r => r.code === this.selectedData.region.code);
                // NCR has no provinces, but has cities directly
                if (region?.code === '1300000000') {
                    return (this.ncrCities && this.ncrCities.length > 0);
                }
                return region && region.provinces && region.provinces.length > 0;
            
            case 'province':
                if (!this.selectedData.province) return false;
                const reg = this.allRegions.find(r => r.code === this.selectedData.region.code);
                const province = reg?.provinces?.find(p => p.code === this.selectedData.province.code);
                return province && province.citiesMunicipalities && province.citiesMunicipalities.length > 0;
            
            case 'city':
                if (!this.selectedData.city) return false;
                const region2 = this.allRegions.find(r => r.code === this.selectedData.region.code);
                // NCR: barangays are attached to region-level cities (no province)
                if (this.selectedData.region?.code === '1300000000' && !this.selectedData.province) {
                    const ncrCity = (this.ncrCities || []).find(c => c.code === this.selectedData.city.code);
                    return ncrCity && ncrCity.barangays && ncrCity.barangays.length > 0;
                }
                const prov = region2?.provinces?.find(p => p.code === this.selectedData.province.code);
                const city = prov?.citiesMunicipalities?.find(c => c.code === this.selectedData.city.code);
                return city && city.barangays && city.barangays.length > 0;
            
            default:
                return false;
        }
    }

    async loadProvinces(regionCode) {
        try {
            console.log(`🔄 Loading provinces for region ${regionCode}...`);
            const region = this.allRegions.find(r => r.code === regionCode);
            
            if (!region) return;

            // Special handling for NCR - no provinces, load cities directly
            if (regionCode === '1300000000') {
                region.provinces = [];
                await this.loadCitiesForNCR(regionCode);
                return;
            }

            // Try to load from API
            try {
                const response = await fetch(`https://psgc.cloud/api/regions/${regionCode}/provinces`);
                if (response.ok) {
                    const apiProvinces = await response.json();
                    region.provinces = apiProvinces;
                    console.log(`✅ Loaded ${apiProvinces.length} provinces from API for region ${regionCode}`);
                }
            } catch (error) {
                console.warn(`⚠️ API failed for region ${regionCode}:`, error.message);
                // Use fallback if needed
                region.provinces = [];
            }
        } catch (error) {
            console.error('❌ Error loading provinces:', error);
        }
    }

    async loadCitiesForNCR(regionCode) {
        try {
            console.log(`🔄 Loading NCR cities via region ${regionCode}...`);
            const response = await fetch(`https://psgc.cloud/api/regions/${regionCode}/cities-municipalities`);
            if (response.ok) {
                this.ncrCities = await response.json();
                // Filter out 'City of Manila' since its districts are handled separately
                this.ncrCities = this.ncrCities.filter(city => city.name !== 'City of Manila');
                // Sort by name for consistency
                this.ncrCities.sort((a, b) => a.name.localeCompare(b.name));
                console.log(`✅ Loaded ${this.ncrCities.length} NCR cities from API (excluding City of Manila)`);
            } else {
                this.ncrCities = [];
            }
        } catch (e) {
            console.warn('⚠️ Failed to load NCR cities:', e.message);
            this.ncrCities = [];
        }
    }

    async loadCities(provinceCode) {
        try {
            console.log(`🔄 Loading cities for province ${provinceCode}...`);
            
            // Find the province data
            let provinceData = null;
            for (const region of this.allRegions) {
                provinceData = region.provinces?.find(prov => prov.code === provinceCode);
                if (provinceData) break;
            }

            if (!provinceData) return;

            // NCR handled at region level (no province)
            if (provinceCode === '1300000000') {
                provinceData.citiesMunicipalities = this.ncrCities || [];
                return;
            }

            // Try to load from API for other provinces
            try {
                const response = await fetch(`https://psgc.cloud/api/provinces/${provinceCode}/cities-municipalities`);
                if (response.ok) {
                    const apiCities = await response.json();
                    provinceData.citiesMunicipalities = apiCities;
                    console.log(`✅ Loaded ${apiCities.length} cities from API for province ${provinceCode}`);
                }
            } catch (error) {
                console.warn(`⚠️ API failed for province ${provinceCode}:`, error.message);
                provinceData.citiesMunicipalities = [];
            }
        } catch (error) {
            console.error('Error loading cities:', error);
        }
    }

    async loadBarangays(cityCode) {
        try {
            console.log(`🔄 Loading barangays for city ${cityCode}...`);
            
            // Find the city data
            let cityData = null;
            if (this.selectedData.region?.code === '1300000000' && !this.selectedData.province) {
                cityData = (this.ncrCities || []).find(c => c.code === cityCode);
            } else {
                for (const region of this.allRegions) {
                    if (region.provinces) {
                        for (const province of region.provinces) {
                            if (province.citiesMunicipalities) {
                                cityData = province.citiesMunicipalities.find(city => city.code === cityCode);
                                if (cityData) break;
                            }
                        }
                    }
                    if (cityData) break;
                }
            }

            if (!cityData) return;

            // Try to load from API
            try {
                const response = await fetch(`https://psgc.cloud/api/cities-municipalities/${cityCode}/barangays`);
                if (response.ok) {
                    const apiBarangays = await response.json();
                    cityData.barangays = apiBarangays;
                    console.log(`✅ Loaded ${apiBarangays.length} barangays from API for city ${cityCode}`);
                }
            } catch (error) {
                console.warn(`⚠️ API failed for city ${cityCode}:`, error.message);
                cityData.barangays = [];
            }
        } catch (error) {
            console.error('Error loading barangays:', error);
        }
    }

    updateBreadcrumb() {
        // Hide Province only for NCR
        const isNCR = this.selectedData.region?.code === '1300000000';
        const levels = isNCR
            ? [
                { key: 'region', label: 'Region' },
                { key: 'city', label: 'City/District' },
                { key: 'barangay', label: 'Barangay' }
              ]
            : [
                { key: 'region', label: 'Region' },
                { key: 'province', label: 'Province' },
                { key: 'city', label: 'City' },
                { key: 'barangay', label: 'Barangay' }
              ];

        this.breadcrumb.innerHTML = '';

        levels.forEach((level, index) => {
            const item = document.createElement('span');
            item.className = 'breadcrumb-item';
            item.textContent = level.label;
            item.dataset.level = level.key;

            if (level.key === this.currentLevel) {
                item.classList.add('active');
            } 
            
            // Decide if this breadcrumb level should be enabled
            const canOpen = (
                level.key === 'region' ||
                (level.key === 'province' && this.selectedData.region) ||
                (level.key === 'city' && (this.selectedData.province || this.selectedData.region?.code === '1300000000')) ||
                (level.key === 'barangay' && this.selectedData.city)
            );

            if (canOpen) {
                item.style.cursor = 'pointer';
                item.addEventListener('click', async () => {
                    this.isSearching = false;
                    this.locationSearch.value = '';

                    // Ensure data is loaded for the target level
                    if (level.key === 'province' && this.selectedData.region) {
                        await this.loadProvinces(this.selectedData.region.code);
                    }
                    if (level.key === 'city') {
                        if (this.selectedData.region?.code === '1300000000') {
                            await this.loadCitiesForNCR(this.selectedData.region.code);
                        } else if (this.selectedData.province) {
                            await this.loadCities(this.selectedData.province.code);
                        }
                    }
                    if (level.key === 'barangay' && this.selectedData.city) {
                        await this.loadBarangays(this.selectedData.city.code);
                    }

                    this.currentLevel = level.key;
                    await this.updateModalContent();
                    this.updateBreadcrumb();
                    this.updateSelectedSection();
                    this.updateConfirmButton();
                });
            } else {
                item.style.opacity = '0.5';
                item.style.cursor = 'not-allowed';
            }

            this.breadcrumb.appendChild(item);
        });
    }

    updateSelectedSection() {
        try {
            const hasSelections = Object.values(this.selectedData).some(v => v !== null);
            
            if (hasSelections) {
                if (this.selectedSection) this.selectedSection.style.display = 'block';
                if (this.selectedItems) this.selectedItems.innerHTML = '';

                Object.entries(this.selectedData).forEach(([key, value]) => {
                    // NCR: hide province chip
                    if (this.selectedData.region?.code === '1300000000' && key === 'province') return;
                    if (value) {
                        const item = document.createElement('div');
                        item.className = 'selected-item';
                        item.innerHTML = `
                            <div class="radio-icon"></div>
                            <span>${value.name}</span>
                        `;
                        if (this.selectedItems) this.selectedItems.appendChild(item);
                    }
                });
            } else {
                if (this.selectedSection) this.selectedSection.style.display = 'none';
            }
        } catch (error) {
            console.error('❌ Error updating selected section:', error);
        }
    }

    updateSelectedAddress() {
        const parts = [];
        
        if (this.selectedData.region) parts.push(this.selectedData.region.name);
        // Skip province for NCR
        if (this.selectedData.province && this.selectedData.region?.code !== '1300000000') {
            parts.push(this.selectedData.province.name);
        }
        if (this.selectedData.city) parts.push(this.selectedData.city.name);
        if (this.selectedData.barangay) parts.push(this.selectedData.barangay.name);

        if (parts.length > 0) {
            this.selectedAddress.textContent = parts.join(', ');
        } else {
            this.selectedAddress.textContent = 'Select Region, Province, City, Barangay';
        }
    }

    updateHiddenAddressField() {
        try {
            const addressFullField = document.getElementById('address_full');
            if (!addressFullField) {
                console.warn('⚠️ Address field not found');
                return;
            }
            
            const parts = [];
            if (this.selectedData.barangay) parts.push(this.selectedData.barangay.name);
            if (this.selectedData.city) parts.push(this.selectedData.city.name);
            // Skip province for NCR
            if (this.selectedData.province && this.selectedData.region?.code !== '1300000000') {
                parts.push(this.selectedData.province.name);
            }
            if (this.selectedData.region) parts.push(this.selectedData.region.name);
            
            addressFullField.value = parts.join(', ');
            console.log('✅ Address saved:', addressFullField.value);
        } catch (error) {
            console.error('❌ Error updating hidden address field:', error);
        }
    }

    updateConfirmButton() {
        // Only allow confirm when Barangay is selected (complete address)
        const isComplete = !!this.selectedData.barangay;
        if (this.modalFooter) this.modalFooter.style.display = 'block';
        if (this.confirmSelection) this.confirmSelection.disabled = !isComplete;
    }
}

// Initialize the address selector when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
new AddressSelector();
// Initialize display with saved address from hidden field if present
const savedAddressField = document.getElementById('address_full');
const selectedAddressLabel = document.getElementById('selectedAddress');
if (savedAddressField && selectedAddressLabel) {
    const saved = (savedAddressField.value || '').trim();
    if (saved) {
        selectedAddressLabel.textContent = saved;
    }
}
});
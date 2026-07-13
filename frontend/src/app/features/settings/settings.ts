import { Component } from '@angular/core';

import { IntegrationsPanel } from '../dashboard/integrations-panel';

@Component({
  selector: 'app-settings',
  imports: [IntegrationsPanel],
  templateUrl: './settings.html',
})
export class Settings {}

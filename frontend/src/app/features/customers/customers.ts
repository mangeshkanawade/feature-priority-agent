import { CurrencyPipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';

import { Api } from '../../core/api';
import { scoreTextClasses, tierClasses } from '../../core/badges';
import { LoadingPanel } from '../../core/loading-panel';
import { CustomerDetail } from '../../core/models';

const TIER_OPTIONS = ['Enterprise', 'Mid-Market', 'Free Tier'];

@Component({
  selector: 'app-customers',
  imports: [CurrencyPipe, LoadingPanel],
  templateUrl: './customers.html',
})
export class Customers {
  private readonly api = inject(Api);
  private readonly router = inject(Router);

  static readonly PAGE_SIZE = 20;

  readonly customers = signal<CustomerDetail[]>([]);
  readonly loading = signal(true);

  readonly searchText = signal('');
  readonly selectedTier = signal<string | null>(null);
  readonly page = signal(1);

  readonly editingId = signal<number | null>(null);
  readonly editName = signal('');
  readonly editTier = signal('');
  readonly editAcv = signal(0);
  readonly saving = signal(false);

  readonly showAddForm = signal(false);
  readonly newName = signal('');
  readonly newTier = signal('Free Tier');
  readonly newAcv = signal(0);
  readonly creating = signal(false);
  readonly createError = signal<string | null>(null);

  protected readonly tierClasses = tierClasses;
  protected readonly scoreTextClasses = scoreTextClasses;
  protected readonly tierOptions = TIER_OPTIONS;

  readonly tiers = computed(() => [...new Set(this.customers().map((c) => c.account_tier))]);

  readonly filteredCustomers = computed(() => {
    const text = this.searchText().trim().toLowerCase();
    const tier = this.selectedTier();
    return this.customers().filter((c) => (!text || c.name.toLowerCase().includes(text)) && (!tier || c.account_tier === tier));
  });

  readonly totalPages = computed(() => Math.max(1, Math.ceil(this.filteredCustomers().length / Customers.PAGE_SIZE)));

  readonly pagedCustomers = computed(() => {
    const start = (this.page() - 1) * Customers.PAGE_SIZE;
    return this.filteredCustomers().slice(start, start + Customers.PAGE_SIZE);
  });

  constructor() {
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.api.listCustomers().subscribe({
      next: (customers) => {
        this.customers.set(customers);
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }

  setSearchText(text: string): void {
    this.searchText.set(text);
    this.page.set(1);
  }

  toggleTier(tier: string): void {
    this.selectedTier.set(this.selectedTier() === tier ? null : tier);
    this.page.set(1);
  }

  goToPage(page: number): void {
    this.page.set(Math.min(Math.max(1, page), this.totalPages()));
  }

  startEdit(customer: CustomerDetail): void {
    this.editingId.set(customer.id);
    this.editName.set(customer.name);
    this.editTier.set(customer.account_tier);
    this.editAcv.set(customer.annual_contract_value);
  }

  cancelEdit(): void {
    this.editingId.set(null);
  }

  saveEdit(id: number): void {
    this.saving.set(true);
    this.api
      .updateCustomer(id, {
        name: this.editName().trim(),
        account_tier: this.editTier(),
        annual_contract_value: this.editAcv(),
      })
      .subscribe({
        next: (updated) => {
          this.customers.update((list) =>
            list.map((c) =>
              c.id === id
                ? { ...c, name: updated.name, account_tier: updated.account_tier, annual_contract_value: updated.annual_contract_value }
                : c,
            ),
          );
          this.saving.set(false);
          this.editingId.set(null);
        },
        error: () => this.saving.set(false),
      });
  }

  toggleAddForm(): void {
    this.showAddForm.update((v) => !v);
    this.createError.set(null);
  }

  createCustomer(): void {
    const name = this.newName().trim();
    if (!name) return;

    this.creating.set(true);
    this.createError.set(null);
    this.api
      .createCustomer({
        name,
        account_tier: this.newTier(),
        annual_contract_value: this.newAcv(),
      })
      .subscribe({
        next: (created) => {
          this.customers.update((list) => [created, ...list]);
          this.creating.set(false);
          this.showAddForm.set(false);
          this.newName.set('');
          this.newTier.set('Free Tier');
          this.newAcv.set(0);
        },
        error: () => {
          this.creating.set(false);
          this.createError.set('Could not add customer. Is the backend running?');
        },
      });
  }

  goToFeature(featureId: number): void {
    this.router.navigate(['/backlog'], { queryParams: { highlight: featureId } });
  }
}

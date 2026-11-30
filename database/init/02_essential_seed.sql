-- Stock Plus - Dados Essenciais de Sistema
-- Contém apenas registros estruturais mínimos indispensáveis para o fluxo básico
-- de vendas e movimentação de estoque funcionar após a criação do banco.

BEGIN;

-- Status obrigatórios do ciclo de vida do pedido (SaleOrder)
INSERT INTO order_statuses (name, color, icon, display_order)
VALUES
    ('Open', '#F59E0B', 'hourglass_empty', 1),
    ('Finished', '#10B981', 'check_circle', 2),
    ('Cancelled', '#EF4444', 'cancel', 3)
ON CONFLICT (name) DO NOTHING;

-- Motivos essenciais de movimentação de estoque usados automaticamente pelo sistema
INSERT INTO stock_movement_reasons (name, movement_type, affects_stock, display_order)
VALUES
    ('Sale', 'EXIT', true, 1),
    ('Order Cancellation', 'ENTRY', true, 2)
ON CONFLICT (name) DO NOTHING;

COMMIT;
